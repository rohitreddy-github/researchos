import fitz
import pytest
from sqlalchemy import func, select

from app.models.knowledge import PaperMethod
from app.models.paper import DocumentChunk, Paper, PaperReference, ProcessingJob
from app.services import document_processor, paper_service
from tests.factories import PAPERS, make_pdf


def count(db, table, **where) -> int:
    return db.scalar(select(func.count()).select_from(table).filter_by(**where))


def test_upload_detects_metadata_and_becomes_ready(client):
    uploaded = client.upload(make_pdf(PAPERS["fedavg"]), "some_file.pdf")
    paper = client.get(f"/papers/{uploaded['id']}")
    assert paper["processing_status"] == "Ready"
    assert paper["title"] == PAPERS["fedavg"].title
    assert paper["authors"] == "Alice Johnson, Bob Smith"
    assert paper["year"] == 2018
    assert paper["doi"] == "10.1234/fedavg.2018"
    assert paper["abstract"].startswith("Training models on mobile devices")
    assert paper["page_count"] >= 1


def test_a_title_given_by_the_user_is_kept(client):
    uploaded = client.upload(make_pdf(PAPERS["vit"]), title="My own title")
    assert client.get(f"/papers/{uploaded['id']}")["title"] == "My own title"


@pytest.mark.parametrize(
    ("content", "status"),
    [(b"", 400), (b"hello, I am a text file", 415)],
)
def test_upload_rejects_files_that_are_not_pdfs(client, content, status):
    client.upload(content, expect=status)
    assert client.get("/papers")["total"] == 0


def test_upload_rejects_large_files_and_duplicates(client, other_client, monkeypatch):
    pdf = make_pdf(PAPERS["vit"])
    client.upload(pdf)
    assert "already in your library" in client.upload(pdf, expect=409)["detail"]
    other_client.upload(pdf)  # another user may own the same file and the same DOI
    monkeypatch.setattr(paper_service.settings, "MAX_UPLOAD_MB", 0)
    client.upload(make_pdf(PAPERS["cnn"]), expect=413)


def test_failed_storage_leaves_no_paper_behind(client, object_storage, monkeypatch):
    def broken(*_):
        raise ConnectionError("down")

    monkeypatch.setattr(object_storage, "put", broken)
    client.upload(make_pdf(PAPERS["vit"]), expect=503)
    assert client.get("/papers")["total"] == 0


def test_damaged_and_empty_pdfs_fail_with_an_explanation(client, db):
    broken = client.upload(b"%PDF-1.7 this is not really a pdf")
    paper = client.get(f"/papers/{broken['id']}")
    assert paper["processing_status"] == "Failed"
    assert "damaged" in paper["processing_error"]

    doc = fitz.open()
    doc.new_page()
    blank = client.upload(doc.tobytes())
    assert "No readable text" in client.get(f"/papers/{blank['id']}")["processing_error"]
    # These can never succeed, so they are not retried.
    assert {j.attempts for j in db.scalars(select(ProcessingJob))} == {1}


def test_temporary_errors_are_retried(client, db, monkeypatch):
    calls = []
    original = document_processor.parse_pdf

    def flaky(path):
        calls.append(path)
        if len(calls) < 3:
            raise ConnectionError("storage hiccup")
        return original(path)

    monkeypatch.setattr(document_processor, "parse_pdf", flaky)
    uploaded = client.upload(make_pdf(PAPERS["vit"]))
    assert client.get(f"/papers/{uploaded['id']}")["processing_status"] == "Ready"
    assert db.scalars(select(ProcessingJob)).one().attempts == 3


def test_repeated_errors_end_in_a_clean_failure(client, db, monkeypatch):
    def broken(_):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(document_processor, "parse_pdf", broken)
    uploaded = client.upload(make_pdf(PAPERS["vit"]))
    paper = client.get(f"/papers/{uploaded['id']}")
    assert paper["processing_status"] == "Failed"
    assert "secret" not in paper["processing_error"]
    assert "secret" in db.scalars(select(ProcessingJob)).one().error


def test_reprocessing_replaces_instead_of_duplicating(client, library, db):
    paper_id = library["fedavg"]["id"]

    def snapshot():
        db.rollback()
        return {
            table.__tablename__: count(db, table, paper_id=paper_id)
            for table in (DocumentChunk, PaperMethod, PaperReference)
        }

    before = snapshot()
    assert all(before.values())
    client.post("/papers/reprocess", {"paper_id": paper_id}, expect=202)
    assert snapshot() == before
    assert client.get(f"/papers/{paper_id}")["processing_status"] == "Ready"


def test_a_running_paper_cannot_be_started_twice(client, library, db):
    paper_id = library["fedavg"]["id"]
    db.query(Paper).filter(Paper.id == paper_id).update({"processing_status": "Embedding"})
    db.commit()
    client.post("/papers/process", {"paper_id": paper_id}, expect=409)
    # ... unless its worker died long ago.
    db.query(ProcessingJob).update(
        {"status": "running", "started_at": None, "created_at": "2020-01-01"}
    )
    db.commit()
    client.post("/papers/process", {"paper_id": paper_id}, expect=202)
    db.rollback()
    jobs = db.query(ProcessingJob).filter(ProcessingJob.paper_id == paper_id)
    assert sorted(job.status for job in jobs) == ["cancelled", "completed"]


def test_delete_removes_everything(client, library, object_storage, db):
    paper_id = library["fedavg"]["id"]
    store = document_processor.get_vector_store()
    assert paper_id in store.paper_vectors([paper_id])
    client.request("DELETE", f"/papers/{paper_id}", 204)
    client.get(f"/papers/{paper_id}", expect=404)
    assert store.paper_vectors([paper_id]) == {}
    assert store.search([1.0] + [0.0] * 255, [paper_id], 10) == []
    assert count(db, DocumentChunk, paper_id=paper_id) == 0
    assert not any(paper_id in name for name in object_storage.objects)


def test_papers_are_private(client, library, other_client):
    paper_id = library["fedavg"]["id"]
    for method, path, body in [
        ("GET", f"/papers/{paper_id}", None),
        ("GET", f"/papers/{paper_id}/file", None),
        ("GET", f"/papers/{paper_id}/knowledge", None),
        ("GET", f"/papers/{paper_id}/citations", None),
        ("PATCH", f"/papers/{paper_id}", {"title": "stolen"}),
        ("DELETE", f"/papers/{paper_id}", None),
        ("POST", "/papers/reprocess", {"paper_id": paper_id}),
        ("POST", "/compare", {"paper_ids": [paper_id, library["vit"]["id"]]}),
        ("POST", "/bookmarks", {"paper_id": paper_id}),
        ("POST", "/search/similar", {"paper_id": paper_id}),
    ]:
        response = other_client.request(method, path, json=body)
        assert response.status_code == 404, path
    assert other_client.get("/papers")["total"] == 0


def test_list_filters_and_sorting(client, library):
    def titles(**params):
        return {p["title"] for p in client.get("/papers", **params)["items"]}

    assert len(titles()) == 6
    assert titles(author="alice") == {library["fedavg"]["title"], library["vit"]["title"]}
    recent = {library[k]["title"] for k in ("cnn", "fedvision", "rag")}
    assert titles(year_from=2022) == recent
    assert titles(topic="SQuAD") == {library["bert"]["title"], library["rag"]["title"]}
    assert titles(q="100%") == set()  # wildcards are treated as text
    by_year = [p["year"] for p in client.get("/papers", sort="year")["items"]]
    assert by_year == sorted(by_year, reverse=True)
    page = client.get("/papers", skip=4, limit=4)
    assert (len(page["items"]), page["total"]) == (2, 6)


def test_editing_metadata_and_tags(client, library):
    path = f"/papers/{library['vit']['id']}"
    body = {"tags": ["Vision", " vision ", "must read"], "is_favorite": True, "year": 2020}
    paper = client.request("PATCH", path, 200, json=body).json()
    assert paper["tags"] == ["must read", "Vision"]
    assert client.get("/papers", tag="vision")["total"] == 1
    assert client.get("/papers", favorite=True)["total"] == 1
    assert client.get("/papers/tags")[0]["count"] == 1
    cleared = client.request("PATCH", path, 200, json={"journal": "", "tags": []}).json()
    assert cleared["journal"] is None
    assert cleared["tags"] == []
    taken = {"doi": "https://doi.org/10.1234/FEDAVG.2018"}
    assert client.request("PATCH", path, json=taken).status_code == 409
    assert client.request("PATCH", path, json={"year": 3000}).status_code == 422


def test_download(client, library):
    response = client.request("GET", f"/papers/{library['vit']['id']}/file", 200)
    assert response.content.startswith(b"%PDF")
    assert response.headers["content-type"] == "application/pdf"


def test_knowledge_is_taken_from_the_paper_itself(client, library):
    knowledge = client.get(f"/papers/{library['fedavg']['id']}/knowledge")
    assert {"Federated Learning", "FedEdge"} <= {m["name"] for m in knowledge["methods"]}
    datasets = {d["name"] for d in knowledge["datasets"]}
    assert {"CIFAR-10", "MNIST"} <= datasets
    assert "ImageNet" not in datasets
    assert any("communication cost" in x["description"] for x in knowledge["limitations"])
    assert knowledge["future_work"]
    assert knowledge["profile"]["extraction_mode"] == "evidence"
    for group in ("methods", "datasets", "limitations"):
        assert all(item["evidence"] and item["page"] for item in knowledge[group])
    entities = client.get(f"/papers/{library['fedavg']['id']}/entities")
    assert all(e["label"] for e in entities)


def test_references_are_linked_to_the_library(client, library):
    citations = client.get(f"/papers/{library['vit']['id']}/citations")
    linked = [r for r in citations["references"] if r["paper_id"]]
    assert [r["paper_id"] for r in linked] == [library["fedavg"]["id"]]
    assert [c["paper_id"] for c in citations["cited_by"]] == [library["cnn"]["id"]]


def test_uploading_a_cited_paper_later_links_it(client):
    citing = client.upload(make_pdf(PAPERS["vit"]))
    path = f"/papers/{citing['id']}/citations"
    assert not any(r["paper_id"] for r in client.get(path)["references"])
    cited = client.upload(make_pdf(PAPERS["fedavg"]))
    assert cited["id"] in {r["paper_id"] for r in client.get(path)["references"]}


def test_status_overview_and_stream(client, library):
    jobs = client.get("/papers/status")
    assert len(jobs) == 6
    assert {j["progress"] for j in jobs} == {100}
    stream = client.request("GET", "/papers/status/stream", 200)
    assert stream.text.startswith("data: [")


def test_retry_failed(client):
    client.upload(b"%PDF-1.7 broken")
    assert client.post("/papers/retry-failed") == {"queued": 1}


def test_collections(client, other_client, library):
    collection = client.post("/collections", {"name": "Edge AI"}, expect=201)
    path = f"/collections/{collection['id']}"
    ids = [library["fedavg"]["id"], library["vit"]["id"]]
    assert client.post(f"{path}/papers", {"paper_ids": ids})["paper_count"] == 2
    assert client.post(f"{path}/papers", {"paper_ids": ids[:1]})["paper_count"] == 2
    assert client.get("/papers", collection_id=collection["id"])["total"] == 2
    detail = client.get(f"/papers/{ids[0]}")
    assert [c["name"] for c in detail["collections"]] == ["Edge AI"]
    client.request("DELETE", f"{path}/papers/{ids[0]}", 204)
    renamed = client.request("PATCH", path, 200, json={"name": "Edge"}).json()
    assert (renamed["name"], renamed["paper_count"]) == ("Edge", 1)
    assert other_client.request("GET", path).status_code == 404
    foreign = other_client.upload(make_pdf(PAPERS["bert"]))["id"]
    client.post(f"{path}/papers", {"paper_ids": [foreign]}, expect=404)
    client.request("DELETE", path, 204)
    assert client.get("/papers")["total"] == 6
