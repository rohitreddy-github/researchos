"""Projects, notes, bookmarks, reading list, dashboard, analytics and admin."""

import fakeredis
import pytest

from app.models.user import ROLE_ADMIN, User
from app.services import analytics_service


def test_projects_collect_everything(client, other_client, library):
    project = client.post("/projects", {"title": "Thesis"}, expect=201)
    path = f"/projects/{project['id']}"
    paper = library["vit"]["id"]
    note = client.post("/notes", {"title": "Idea", "kind": "idea"}, expect=201)
    chat = client.post("/chat/ask", {"question": "Explain federated learning"})
    body = {"paper_ids": [paper, library["cnn"]["id"]]}
    comparison = client.post("/compare", body, expect=201)
    review = client.post("/literature-review", body, expect=202)
    started = client.post("/research-gap/analyze", {}, expect=202)
    report = client.get(f"/research-gap/{started['id']}")
    gap = next(g for g in report["gaps"] if g["questions"])
    question = gap["questions"][0]

    for kind, item_id in [
        ("paper", paper),
        ("note", note["id"]),
        ("chat", chat["session_id"]),
        ("comparison", comparison["id"]),
        ("review", review["id"]),
        ("gap", gap["id"]),
        ("question", question["id"]),
        ("paper", paper),  # attaching twice changes nothing
    ]:
        item = {"item_type": kind, "item_id": item_id}
        detail = client.post(f"{path}/items", item, expect=201)
    assert detail["item_count"] == 7
    items = {i["item_type"]: i for i in detail["items"]}
    assert items["paper"]["title"] == library["vit"]["title"]
    assert items["question"]["title"] == question["question"]
    assert items["question"]["link_id"] == items["gap"]["link_id"] == gap["id"]

    # Items disappear together with what they point to.
    client.request("DELETE", f"/notes/{note['id']}", 204)
    client.request("DELETE", f"{path}/items/{items['gap']['id']}", 204)
    kinds = {i["item_type"] for i in client.get(path)["items"]}
    assert kinds == {"paper", "chat", "comparison", "review", "question"}

    own = other_client.post("/projects", {"title": "Other"}, expect=201)
    item = {"item_type": "paper", "item_id": paper}
    other_client.post(f"/projects/{own['id']}/items", item, expect=404)
    assert other_client.request("GET", path).status_code == 404

    client.request("DELETE", path, 204)
    assert client.get("/projects") == []
    assert client.get("/papers")["total"] == 6


def test_project_tasks_and_status(client):
    project = client.post("/projects", {"title": "Thesis"}, expect=201)
    path = f"/projects/{project['id']}"
    task = client.post(f"{path}/tasks", {"title": "Read papers"}, expect=201)
    client.post(f"{path}/tasks", {"title": "Write"}, expect=201)
    client.request("PATCH", f"{path}/tasks/{task['id']}", 200, json={"done": True})
    summary = client.get("/projects")[0]
    assert (summary["task_count"], summary["tasks_done"]) == (2, 1)
    client.request("DELETE", f"{path}/tasks/{task['id']}", 204)
    client.request("PATCH", f"{path}/tasks/{task['id']}", 404, json={"done": True})
    body = {"status": "archived", "description": "done"}
    updated = client.request("PATCH", path, 200, json=body).json()
    assert (updated["status"], updated["description"]) == ("archived", "done")
    client.post("/projects", {"title": "   "}, expect=422)


def test_notes(client, other_client, library):
    paper = library["vit"]["id"]
    link = {"type": "paper", "id": paper, "label": "ViT"}
    body = {"title": "Loss", "content": "# $E=mc^2$", "paper_id": paper, "page": 2}
    note = client.post("/notes", body | {"links": [link]}, expect=201)
    assert note["links"] == [link]
    client.post("/notes", {"title": "Other", "kind": "hypothesis"}, expect=201)
    assert [n["title"] for n in client.get("/notes", paper_id=paper)] == ["Loss"]
    assert [n["title"] for n in client.get("/notes", kind="hypothesis")] == ["Other"]
    assert [n["title"] for n in client.get("/notes", q="mc^2")] == ["Loss"]
    path = f"/notes/{note['id']}"
    edited = client.request("PATCH", path, 200, json={"content": "new", "page": None})
    assert (edited.json()["content"], edited.json()["page"]) == ("new", None)
    assert edited.json()["title"] == "Loss"
    for method in ("GET", "DELETE"):
        assert other_client.request(method, path).status_code == 404
    other_client.post("/notes", body, expect=404)  # somebody else's paper


def test_bookmarks_and_reading_list(client, other_client, library):
    paper = library["vit"]["id"]
    bookmark = client.post("/bookmarks", {"paper_id": paper, "page": 3}, expect=201)
    assert client.get("/bookmarks", paper_id=paper)[0]["page"] == 3
    path = f"/bookmarks/{bookmark['id']}"
    assert other_client.request("DELETE", path).status_code == 404
    client.request("DELETE", path, 204)

    entry = client.post("/reading-list", {"paper_id": paper}, expect=201)
    assert entry["status"] == "to_read"
    again = client.post("/reading-list", {"paper_id": paper}, expect=201)
    assert again["id"] == entry["id"]
    path = f"/reading-list/{entry['id']}"
    client.request("PATCH", path, 200, json={"status": "reading"})
    assert client.get("/reading-list")[0]["status"] == "reading"
    overview = client.get("/workspace")
    assert len(overview["reading_list"]) == 1
    client.request("DELETE", path, 204)
    assert client.get("/reading-list") == []


def test_dashboard_and_analytics_count_real_activity(client, other_client, library):
    paper = library["vit"]["id"]
    client.request("POST", f"/papers/{paper}/reading", 204, json={"seconds": 90})
    client.post("/search", {"query": "federated learning"})
    client.post("/chat/ask", {"question": "Explain federated learning"})

    board = client.get("/dashboard")
    assert board["stats"]["papers"] == board["stats"]["papers_ready"] == 6
    assert board["stats"]["ai_queries"] == 1
    assert board["stats"]["reading_seconds"] == 90
    assert board["stats"]["storage_bytes"] > 0
    assert len(board["activity"]["uploads"]) == 30
    assert board["activity"]["uploads"][-1]["value"] == 6
    assert board["recent_searches"][0]["query"] == "federated learning"
    assert board["insights"]["favorite_authors"][0]["count"] == 2
    # Cited by four papers in the library, but not in it.
    missing = board["insights"]["suggested_reading"][0]
    assert missing["title"] == "Gradient based learning applied to documents"

    stats = client.get("/analytics", days=7)
    assert len(stats["reading_seconds"]) == 7
    assert stats["reading_seconds"][-1]["value"] == 90
    assert stats["most_read"][0]["paper_id"] == paper
    assert {y["name"] for y in stats["publication_years"]} >= {"2018", "2021"}
    assert other_client.get("/dashboard")["stats"]["papers"] == 0


def test_ai_usage_is_recorded(client, library, fake_llm):
    fake_llm.answers = ["Fine [1]."]
    client.post("/chat/ask", {"question": "Explain federated learning"})
    client.post("/chat/ask", {"question": "Explain federated averaging"})
    usage = client.get("/analytics")["ai_usage"]
    assert usage[0]["feature"] == "chat"
    assert (usage[0]["requests"], usage[0]["failures"]) == (2, 1)


@pytest.fixture
def admin(client, db):
    db.query(User).filter(User.email == client.email).update({"role": ROLE_ADMIN})
    db.commit()
    return client


def test_admin_is_protected(client):
    client.get("/admin/metrics", expect=403)
    client.get("/admin/users", expect=403)


def test_admin_metrics(admin, library, monkeypatch):
    redis = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(analytics_service, "get_redis", lambda: redis)
    redis.lpush("celery", "task")
    admin.upload(b"%PDF-1.7 broken", "broken.pdf")
    metrics = admin.get("/admin/metrics")
    assert metrics["health"] == {
        "database": "ok",
        "redis": "ok",
        "vector_store": "ok",
        "object_storage": "ok",
    }
    assert metrics["queue_length"] == 1
    assert metrics["jobs"]["by_status"] == {"completed": 6, "failed": 1}
    assert metrics["papers"]["total"] == 7
    assert metrics["errors"][0]["source"] == "document pipeline"


def test_admin_can_lock_accounts(admin, other_client):
    users = admin.get("/admin/users", q="grace")
    assert users["total"] == 1
    path = f"/admin/users/{users['items'][0]['id']}"
    admin.request("PATCH", path, 200, json={"is_active": False})
    assert other_client.request("GET", "/users/me").status_code in (401, 403)
    admin.request("PATCH", f"/admin/users/{admin.id}", 409, json={"role": "user"})
