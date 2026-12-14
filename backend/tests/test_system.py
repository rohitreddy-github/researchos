"""Errors, health, caching, limits, configuration, migrations and the command line."""

import io
import subprocess
import sys

import fakeredis
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect, text

from app import cli
from app.core import cache
from app.core.config import Settings, settings
from app.core.limiter import limiter
from app.db.base import Base
from app.db.session import engine
from app.main import app
from app.models.user import User
from app.services import analytics_service
from tests.factories import PAPERS, make_pdf


def test_errors_share_one_shape(client):
    response = client.http.get(
        "/api/v1/papers/00000000-0000-0000-0000-000000000000",
        headers={"X-Request-ID": "trace-1"},
    )
    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "trace-1"
    assert response.json() == {
        "success": False,
        "error": {
            "code": "NOT_FOUND",
            "message": "Paper not found",
            "request_id": "trace-1",
        },
        "detail": "Paper not found",
    }
    invalid = client.request("POST", "/search", 422, json={"query": ""}).json()
    assert invalid["error"]["details"][0]["field"] == "query"
    assert client.request("GET", "/nothing-here", 404).json()["success"] is False


def test_unexpected_errors_hide_details(client, monkeypatch):
    redis = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(analytics_service, "get_redis", lambda: redis)

    def broken(*_):
        raise RuntimeError("password=hunter2")

    monkeypatch.setattr(analytics_service, "dashboard", broken)
    response = client.request("GET", "/dashboard", 500)
    assert "hunter2" not in response.text
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert response.json()["error"]["request_id"]
    (entry,) = redis.lrange(analytics_service.ERROR_LOG_KEY, 0, -1)
    assert "RuntimeError" in entry
    assert "hunter2" not in entry


def test_health_and_metrics(client):
    http = client.http
    assert http.get("/health").json()["status"] == "ok"
    ready = http.get("/health/ready")  # Redis is not running in the tests
    assert ready.status_code == 503
    assert ready.json()["checks"]["database"] == "ok"
    assert ready.json()["checks"]["redis"].startswith("error")
    text_ = http.get("/metrics").text
    assert 'route="/api/v1/auth/login"' in text_


def test_metrics_use_route_templates(client):
    client.request("GET", "/papers/123/file")
    client.request("GET", "/papers")
    client.http.get("/no/such/page")
    text_ = client.http.get("/metrics").text
    for route in ("/api/v1/papers/{paper_id}/file", "/api/v1/papers", "unmatched"):
        assert f'http_requests_total{{method="GET",route="{route}"' in text_
    assert "/no/such/page" not in text_


def test_security_headers_and_cors():
    http = TestClient(app)
    response = http.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    stranger = http.get("/health", headers={"Origin": "https://evil.example"})
    assert "Access-Control-Allow-Origin" not in stranger.headers


def test_everything_except_auth_needs_a_login():
    http = TestClient(app)
    public = {
        f"/auth/{name}" for name in ("register", "login", "google", "refresh", "providers")
    }
    for path, methods in app.openapi()["paths"].items():
        route = path.removeprefix("/api/v1")
        if not path.startswith("/api/v1") or route in public:
            continue
        for method in methods:
            url = path.replace("{", "").replace("}", "")
            assert http.request(method, url).status_code == 401, (method, path)


# --- Cache and limits ------------------------------------------------------------------


@pytest.fixture
def redis(monkeypatch):
    server = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(cache, "get_redis", lambda: server)
    monkeypatch.setattr(settings, "CACHE_ENABLED", True)
    return server


def test_cache_is_dropped_when_the_library_changes(redis):
    calls = []

    def compute():
        calls.append(1)
        return {"n": len(calls)}

    assert cache.cached("u1", "x", {"a": 1}, compute) == {"n": 1}
    assert cache.cached("u1", "x", {"a": 1}, compute) == {"n": 1}
    assert cache.cached("u1", "x", {"a": 2}, compute) == {"n": 2}
    assert cache.cached("u2", "x", {"a": 1}, compute) == {"n": 3}
    cache.invalidate_user("u1")
    assert cache.cached("u1", "x", {"a": 1}, compute) == {"n": 4}
    assert cache.cached("u2", "x", {"a": 1}, compute) == {"n": 3}


def test_search_results_are_fresh_after_an_upload(redis, client):
    query = {"query": "federated learning"}
    assert client.post("/search", query)["total"] == 0
    client.upload(make_pdf(PAPERS["fedavg"]))
    assert client.post("/search", query)["total"] == 1
    assert client.post("/search", query)["total"] == 1  # now from the cache
    assert any(key.startswith("cache:search") for key in redis.scan_iter())


def test_cache_failures_are_harmless(monkeypatch):
    monkeypatch.setattr(settings, "CACHE_ENABLED", True)  # and no Redis running
    cache.get_redis.cache_clear()
    assert cache.cached("u", "x", {}, lambda: 5) == 5
    cache.invalidate_user("u")


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(limiter, "enabled", True)
    limiter.reset()
    wrong = {"username": client.email, "password": "wrong password"}
    codes = [
        client.http.post("/api/v1/auth/login", data=wrong).status_code for _ in range(40)
    ]
    limiter.reset()
    assert codes[0] == 401
    assert codes[-1] == 429


# --- Configuration ---------------------------------------------------------------------


def test_production_needs_a_real_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            SECRET_KEY="supersecretkey_change_in_production",
        )
    Settings(_env_file=None, ENVIRONMENT="production", SECRET_KEY="x" * 40)


# --- Migrations and commands -----------------------------------------------------------


@pytest.fixture
def empty_database(monkeypatch):
    """A second database, so that migrations do not touch the one the tests share."""
    name = "researchos_test_migrations"
    admin = create_engine(engine.url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {name}"))
    url = engine.url.set(database=name)
    monkeypatch.setattr(settings, "DATABASE_URL", url.render_as_string(False))
    target = create_engine(url)
    monkeypatch.setattr(cli, "engine", target)
    yield target
    target.dispose()
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
    admin.dispose()


def test_migrations_build_the_schema_of_the_models(empty_database, capsys):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    cli.migrate()
    cli.migrate()  # running it again is harmless
    assert "up to date" in capsys.readouterr().out
    assert set(Base.metadata.tables) <= set(inspect(empty_database).get_table_names())
    with empty_database.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, Base.metadata) == []


def test_make_admin(client, db, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["cli", "make-admin", client.email])
    cli.main()
    assert db.query(User).filter_by(email=client.email).one().role == "admin"
    monkeypatch.setattr("sys.argv", ["cli", "make-admin", "nobody@example.com"])
    with pytest.raises(SystemExit, match="No account"):
        cli.main()


def test_reset_password_signs_out_everywhere(client, monkeypatch):
    monkeypatch.setattr("getpass.getpass", lambda _: "a brand new password")
    monkeypatch.setattr("sys.argv", ["cli", "reset-password", client.email])
    cli.main()
    body = {"refresh_token": client.tokens["refresh_token"]}
    client.request("POST", "/auth/refresh", 401, json=body)
    client.password = "a brand new password"
    client.login()


def test_reprocess_all(client, library, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["cli", "reprocess-all"])
    cli.main()
    assert "Queued 6 papers" in capsys.readouterr().out
    assert client.get("/papers", status="Ready")["total"] == 6


def test_files_survive_export_and_import(
    client, library, object_storage, monkeypatch, capsys
):
    before = dict(object_storage.objects)
    assert len(before) == 6
    archive = io.BytesIO()
    stdout = io.TextIOWrapper(archive, write_through=True)
    with monkeypatch.context() as patch:
        patch.setattr("sys.stdout", stdout)
        cli.export_files()

    object_storage.objects.clear()
    archive.seek(0)
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(archive))
    cli.import_files()
    assert "Restored 6 files" in capsys.readouterr().out
    assert object_storage.objects == before


def test_the_worker_process_knows_all_tables():
    """It imports less than the API does, so this needs a process of its own."""
    code = (
        "import app.worker.tasks, app.services.document_processor\n"
        "from app.models.paper import Paper\n"
        "assert Paper.metadata.sorted_tables\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
