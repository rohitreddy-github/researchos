"""Maintenance commands: ``python -m app.cli <command>``."""

import argparse
import getpass
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

from sqlalchemy import inspect, select

from app.core.security import get_password_hash
from app.db.session import engine, session_scope
from app.models.paper import Paper
from app.models.user import ROLE_ADMIN, User
from app.repositories import refresh_token_repo, user_repo

_ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def migrate() -> None:
    """Bring the database schema up to date."""
    from alembic import command
    from alembic.config import Config

    config = Config(str(_ALEMBIC_INI))
    tables = inspect(engine).get_table_names()
    if "users" in tables and "alembic_version" not in tables:
        # Created by version 0.1, which had no migrations.
        print("Existing database without migrations found; starting from revision 0001")
        command.stamp(config, "0001")
    command.upgrade(config, "head")
    print("Database is up to date")


def _find_user(db, email: str) -> User:
    user = user_repo.get_by_email(db, email)
    if user is None:
        sys.exit(f"No account with the email address {email}")
    return user


def make_admin(email: str) -> None:
    with session_scope() as db:
        _find_user(db, email).role = ROLE_ADMIN
        db.commit()
    print(f"{email} is now an administrator")


def reset_password(email: str) -> None:
    password = getpass.getpass("New password: ")
    if not 8 <= len(password.encode()) <= 72:
        sys.exit("The password must be 8 to 72 characters long")
    with session_scope() as db:
        user = _find_user(db, email)
        user.hashed_password = get_password_hash(password)
        refresh_token_repo.revoke_all(db, user.id)
        db.commit()
    print("Password changed; all sessions were signed out")


def reprocess_all() -> None:
    """Queue every paper again, for example after changing the embedding model."""
    from app.services import paper_service

    with session_scope() as db:
        papers = db.scalars(select(Paper).where(Paper.file_path.is_not(None))).all()
        for paper in papers:
            paper_service.enqueue(db, paper)
    print(f"Queued {len(papers)} papers")


def download_models() -> None:
    """Download the search models, so that the first search does not have to wait."""
    from app.ai.embeddings import load_models

    try:
        load_models()
    except Exception as exc:
        # Not fatal: the models are requested again when they are first needed.
        print(f"The search models could not be loaded yet: {exc}", file=sys.stderr)
    else:
        print("The search models are ready")


def export_files() -> None:
    """Write all PDFs to the standard output as a tar archive."""
    from app.core.storage import get_storage

    storage = get_storage()
    with session_scope() as db:
        names = db.scalars(
            select(Paper.file_path).where(Paper.file_path.is_not(None))
        ).all()
    saved = 0
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|") as archive:
        for name in names:
            if not storage.exists(name):
                print(f"Missing in the storage: {name}", file=sys.stderr)
                continue
            # The archive needs the size of a file before its content.
            with tempfile.TemporaryFile() as copy:
                for block in storage.stream(name):
                    copy.write(block)
                entry = tarfile.TarInfo(name)
                entry.size = copy.tell()
                copy.seek(0)
                archive.addfile(entry, copy)
            saved += 1
    print(f"Saved {saved} of {len(names)} files", file=sys.stderr)


def import_files() -> None:
    """Store the PDFs of an archive made by export-files, read from the standard input."""
    from app.core.storage import get_storage

    storage, restored = get_storage(), 0
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as archive:
        for entry in archive:
            content = archive.extractfile(entry)
            if content is None:
                continue
            with tempfile.TemporaryFile() as copy:
                shutil.copyfileobj(content, copy)
                copy.seek(0)
                storage.put(entry.name, copy, entry.size, "application/pdf")
            restored += 1
    print(f"Restored {restored} files")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    simple = {
        "migrate": migrate,
        "download-models": download_models,
        "reprocess-all": reprocess_all,
        "export-files": export_files,
        "import-files": import_files,
    }
    for name, run in simple.items():
        commands.add_parser(name, help=run.__doc__)
    for name, description in (
        ("make-admin", "Give an account administrator access."),
        ("reset-password", "Set a new password for an account."),
    ):
        commands.add_parser(name, help=description).add_argument("email")
    args = parser.parse_args()
    if args.command in simple:
        simple[args.command]()
    elif args.command == "make-admin":
        make_admin(args.email)
    else:
        reset_password(args.email)


if __name__ == "__main__":
    main()
