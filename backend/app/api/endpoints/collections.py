from uuid import UUID

from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.core.cache import invalidate_user
from app.models.paper import Collection
from app.repositories import collection_repo
from app.schemas.paper import (
    CollectionCreate,
    CollectionResponse,
    CollectionUpdate,
    PaperIds,
)

router = APIRouter()


def _response(collection: Collection, count: int) -> dict:
    return {
        "id": collection.id,
        "name": collection.name,
        "description": collection.description,
        "created_at": collection.created_at,
        "paper_count": count,
    }


@router.get("", response_model=list[CollectionResponse])
def list_collections(db: DB, user: CurrentUser):
    return [_response(c, n) for c, n in collection_repo.list_with_counts(db, user.id)]


@router.post("", response_model=CollectionResponse, status_code=201)
def create_collection(db: DB, user: CurrentUser, body: CollectionCreate):
    collection = Collection(user_id=user.id, **body.model_dump())
    db.add(collection)
    db.commit()
    return _response(collection, 0)


@router.get("/{collection_id}", response_model=CollectionResponse)
def get_collection(db: DB, user: CurrentUser, collection_id: UUID):
    """Use `GET /papers?collection_id=` for the papers in it."""
    collection = collection_repo.get(db, user.id, collection_id)
    return _response(collection, collection_repo.paper_count(db, collection.id))


@router.patch("/{collection_id}", response_model=CollectionResponse)
def update_collection(
    db: DB, user: CurrentUser, collection_id: UUID, body: CollectionUpdate
):
    collection = collection_repo.get(db, user.id, collection_id)
    if body.name is not None:
        collection.name = body.name
    if "description" in body.model_fields_set:
        collection.description = body.description or None
    db.commit()
    return _response(collection, collection_repo.paper_count(db, collection.id))


@router.delete("/{collection_id}", status_code=204)
def delete_collection(db: DB, user: CurrentUser, collection_id: UUID) -> None:
    """Delete the collection. Its papers stay in the library."""
    db.delete(collection_repo.get(db, user.id, collection_id))
    db.commit()
    invalidate_user(user.id)


@router.post("/{collection_id}/papers", response_model=CollectionResponse)
def add_papers(db: DB, user: CurrentUser, collection_id: UUID, body: PaperIds):
    collection = collection_repo.get(db, user.id, collection_id)
    collection_repo.add_papers(db, collection, body.paper_ids)
    db.commit()
    invalidate_user(user.id)
    return _response(collection, collection_repo.paper_count(db, collection.id))


@router.delete("/{collection_id}/papers/{paper_id}", status_code=204)
def remove_paper(db: DB, user: CurrentUser, collection_id: UUID, paper_id: UUID) -> None:
    collection = collection_repo.get(db, user.id, collection_id)
    collection_repo.remove_paper(db, collection, paper_id)
    db.commit()
    invalidate_user(user.id)
