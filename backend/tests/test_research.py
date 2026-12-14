"""Comparison, literature review, gap analysis and graphs."""

import csv
import io
import json
import re

import fitz

from app.ai.llm import LLMError
from app.models.literature_review import LiteratureReview
from app.services.compare_service import CATEGORIES
from app.services.review_service import REFERENCES, SECTIONS, verify_sections


def ids(library, *keys):
    return [library[k]["id"] for k in keys]


def test_comparison_from_extracted_facts(client, library):
    body = {"paper_ids": ids(library, "vit", "cnn")}
    comparison = client.post("/compare", body, expect=201)
    data = comparison["data"]
    assert data["mode"] == "evidence"
    assert [c["category"] for c in data["categories"]] == list(CATEGORIES)
    rows = {c["category"]: c for c in data["categories"]}
    vit, cnn = body["paper_ids"]
    assert "ImageNet" in rows["Datasets"]["details"][vit]
    assert "CIFAR-10" in rows["Datasets"]["details"][cnn]
    assert "88.5%" in rows["Evaluation Metrics"]["details"][vit]
    assert rows["Limitations"]["sources"][vit][0]["page"] == 1
    assert "Adam" in rows["Training Strategy"]["details"][vit]
    assert comparison["summary"]
    assert data["recommendation"]
    assert client.get("/compare")[0]["id"] == comparison["id"]


def test_comparison_only_accepts_model_cells_with_valid_citations(
    client, library, fake_llm
):
    vit, cnn = ids(library, "vit", "cnn")
    fake_llm.answers = [
        json.dumps(
            {
                "categories": {
                    "Methodology": {
                        "P1": {"text": "Uses patches [1].", "cites": [1]},
                        "P2": {"text": "Invented claim.", "cites": [1]},  # P1's passage
                    },
                    "Made up category": {"P1": {"text": "x", "cites": [1]}},
                },
                "summary": "P1 uses patches.",
                "key_differences": ["P1 needs more data than P2."],
                "recommendation": "Read P2 first.",
            }
        )
    ]
    comparison = client.post("/compare", {"paper_ids": [vit, cnn]}, expect=201)
    rows = {c["category"]: c for c in comparison["data"]["categories"]}
    assert rows["Methodology"]["details"][vit] == "Uses patches."
    assert "Invented" not in rows["Methodology"]["details"][cnn]
    assert "Made up category" not in rows
    assert comparison["data"]["mode"] == "llm"
    assert library["vit"]["title"] in comparison["summary"]


def test_comparison_survives_a_broken_model(client, library, fake_llm):
    fake_llm.answers = ["this is not json"]
    body = {"paper_ids": ids(library, "vit", "cnn")}
    assert client.post("/compare", body, expect=201)["data"]["mode"] == "evidence"


def test_comparison_input_is_validated(client, library):
    one = ids(library, "vit")
    client.post("/compare", {"paper_ids": one}, expect=422)
    client.post("/compare", {"paper_ids": one * 2}, expect=422)
    broken = client.upload(b"%PDF-1.7 broken")["id"]
    client.post("/compare", {"paper_ids": [*one, broken]}, expect=409)


def test_comparison_exports(client, other_client, library):
    body = {"paper_ids": ids(library, "vit", "cnn", "bert"), "name": "=cmd()"}
    path = f"/compare/{client.post('/compare', body, expect=201)['id']}"

    markdown = client.request("GET", f"{path}/export?format=md", 200)
    assert library["vit"]["title"] in markdown.text
    assert "attachment" in markdown.headers["content-disposition"]

    text = client.request("GET", f"{path}/export?format=csv", 200).content.decode(
        "utf-8-sig"
    )
    rows = list(csv.reader(io.StringIO(text)))
    assert [r[0] for r in rows[1:]] == list(CATEGORIES)
    assert all(not cell.startswith(("=", "+", "-", "@")) for row in rows for cell in row)

    pdf = client.request("GET", f"{path}/export?format=pdf", 200).content
    with fitz.open(stream=pdf) as doc:
        content = "".join(page.get_text() for page in doc)
    assert "Executive summary" in content
    assert "CIFAR-10" in content

    assert client.request("GET", f"{path}/export?format=docx").status_code == 422
    assert other_client.request("GET", path).status_code == 404
    client.request("DELETE", path, 204)
    client.get(path, expect=404)


def test_review_by_topic(client, library):
    created = client.post("/literature-review", {"topic": "Federated learning"}, expect=202)
    review = client.get(f"/literature-review/{created['id']}")
    assert review["status"] == "completed"
    assert [s["title"] for s in review["sections"]] == [*SECTIONS, REFERENCES]
    titles = {c["title"] for c in review["citations"]}
    assert {library["fedavg"]["title"], library["fedvision"]["title"]} <= titles
    assert library["bert"]["title"] not in titles
    # Every paragraph cites something, and only sources that exist.
    for section in review["sections"][:-1]:
        for block in re.split(r"\n\s*\n", section["content"]):
            if not block.startswith("#") and not block.endswith(":"):
                assert re.search(r"\[\d+\]", block), (section["title"], block)
        numbers = {int(n) for n in re.findall(r"\[(\d+)\]", section["content"])}
        assert numbers <= {c["number"] for c in review["citations"]}


def test_review_from_selected_papers(client, library):
    body = {"paper_ids": ids(library, "bert", "rag")}
    created = client.post("/literature-review", body, expect=202)
    review = client.get(f"/literature-review/{created['id']}")
    assert set(review["paper_ids"]) == set(body["paper_ids"])
    assert "Question Answering" in review["title"]


def test_review_text_from_the_model_is_verified(client, library, fake_llm):
    fake_llm.answers = [
        json.dumps(
            {
                "Introduction": "Cited paragraph [1].\n\nUncited claim.\n\nBad cite [42].",
                "Background": "Cited paragraph [1].\n\nAnother one [2].",
                "Conclusion": "No citation at all.",
            }
        )
    ]
    body = {"paper_ids": ids(library, "fedavg", "fedvision")}
    created = client.post("/literature-review", body, expect=202)
    review = client.get(f"/literature-review/{created['id']}")
    content = {s["title"]: s["content"] for s in review["sections"]}
    assert review["mode"] == "llm"
    assert content["Introduction"] == "Cited paragraph [1]."
    assert content["Background"] == "Another one [2]."  # the repeated paragraph is gone
    assert re.search(r"\[1\]", content["Conclusion"])  # fell back to the factual draft


def test_review_failures_are_reported(client, library):
    client.post("/literature-review", {}, expect=422)
    created = client.post("/literature-review", {"topic": "Medieval poetry"}, expect=202)
    review = client.get(f"/literature-review/{created['id']}")
    assert review["status"] == "failed"
    assert "No paper in your library matches" in review["error"]
    path = f"/literature-review/{created['id']}/export?format=md"
    assert client.request("GET", path).status_code == 409


def test_review_edits_are_saved_and_exported(client, other_client, library):
    body = {"paper_ids": ids(library, "bert", "rag")}
    path = f"/literature-review/{client.post('/literature-review', body, 202)['id']}"
    section = client.get(path)["sections"][0]
    edited = "My **edited** text with <script>alert(1)</script> [1]."
    url = f"{path}/sections/{section['id']}"
    assert other_client.request("PUT", url, json={"content": "x"}).status_code == 404
    client.request("PUT", url, 200, json={"content": edited})
    assert client.get(path)["sections"][0]["content"] == edited
    client.request("PATCH", path, 200, json={"title": "Renamed"})

    markdown = client.request("GET", f"{path}/export?format=md", 200).text
    assert markdown.startswith("# Renamed")
    assert edited in markdown
    pdf = client.request("GET", f"{path}/export?format=pdf", 200).content
    with fitz.open(stream=pdf) as doc:
        text = "".join(page.get_text() for page in doc)
    assert "edited" in text
    assert "alert(1)" in text  # shown as text instead of being interpreted
    client.request("DELETE", path, 204)
    assert client.get("/literature-review") == []


def test_verify_sections_keeps_tables_and_drops_empty_headings():
    table = "| Paper | Result |\n| --- | --- |\n| A [1] | 3 |"
    answer = {
        "Method Comparison": f"## Method Comparison\n\n### Results\n\n{table}\n\n### X"
    }
    assert verify_sections(answer, 1) == {"Method Comparison": f"### Results\n\n{table}"}


def test_gap_analysis(client, other_client, library):
    started = client.post("/research-gap/analyze", {}, expect=202)
    report = client.get(f"/research-gap/{started['id']}")
    assert report["status"] == "completed", report["error"]
    assert report["gaps"]

    for gap in report["gaps"]:
        assert "indexed literature" in gap["description"]
        assert gap["evidence"], gap["title"]
        assert gap["novelty"] in ("High", "Medium", "Low")
        assert 0 < gap["confidence"] < 1
        assert set(gap["paper_ids"]) <= {p["id"] for p in library.values()}
    questions = [q for g in report["gaps"] for q in g["questions"]]
    assert 3 <= len(questions) <= 10
    assert all(q["motivation"] and q["feasibility"] for q in questions)

    analysis = report["analysis"]
    themes = {t["name"]: t["paper_count"] for t in analysis["limitation_themes"]}
    assert themes["High computational cost"] >= 3
    assert themes["Communication overhead"] == 2
    assert analysis["clusters"]
    pairs = [{c["first"], c["second"]} for c in analysis["contradictions"]]
    assert {"Vision Transformer", "Convolutional Neural Network"} in pairs
    assert "contradiction" in {g["gap_type"] for g in report["gaps"]}

    gap = report["gaps"][0]
    assert client.get(f"/research-gap/gaps/{gap['id']}")["title"] == gap["title"]
    assert other_client.request("GET", f"/research-gap/{report['id']}").status_code == 404
    other = other_client.request("GET", f"/research-gap/gaps/{gap['id']}")
    assert other.status_code == 404
    client.request("DELETE", f"/research-gap/{report['id']}", 204)
    assert client.get("/research-gap") == []


def test_gap_analysis_rejects_claims_of_global_novelty(client, library, fake_llm):
    question = {
        "question": "Can smaller models lower the cost of training?",
        "motivation": "Several indexed papers report a high cost.",
        "feasibility": "CIFAR-10 is used by the supporting papers.",
        "expected_impact": "Cheaper training on edge devices.",
    }
    boast = question | {"motivation": "The first of its kind!"}
    fake_llm.answers = [
        json.dumps(
            {
                "gaps": [
                    {
                        "id": 1,
                        "reasoning": "This has never been done by anyone before.",
                        "questions": [boast],
                    },
                    {
                        "id": 2,
                        "reasoning": "Two papers agree on this.",
                        "questions": [question],
                    },
                    {"id": 99, "reasoning": "Unknown gap, must be ignored."},
                ]
            }
        )
    ]
    started = client.post("/research-gap/analyze", {}, expect=202)
    report = client.get(f"/research-gap/{started['id']}")
    first, second = report["gaps"][:2]
    assert report["mode"] == "llm"
    assert "never been done" not in first["reasoning"]
    assert "first of its kind" not in json.dumps(first["questions"])
    assert second["reasoning"] == "Two papers agree on this."
    assert second["questions"][0]["question"] == question["question"]


def test_gap_analysis_needs_papers_and_survives_model_errors(client, library, fake_llm):
    only = {"paper_ids": ids(library, "vit")}
    client.post("/research-gap/analyze", only, expect=409)
    fake_llm.answers = [LLMError("down")]
    body = {"filters": {"year_from": 2021}, "title": "Recent"}
    started = client.post("/research-gap/analyze", body, expect=202)
    report = client.get(f"/research-gap/{started['id']}")
    assert (report["title"], report["mode"], report["status"]) == (
        "Recent",
        "evidence",
        "completed",
    )
    assert len(report["paper_ids"]) == 4


def test_unexpected_worker_errors_end_in_failed(client, library, db, monkeypatch):
    from app.services import gap_service, review_service

    def broken(*_args, **_kwargs):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(gap_service, "load_facts", broken)
    monkeypatch.setattr(review_service, "load_facts", broken)
    report = client.post("/research-gap/analyze", {}, expect=202)
    assert (report["status"], "secret" in report["error"]) == ("failed", False)
    review = client.post("/literature-review", {"topic": "Federated learning"}, expect=202)
    assert (review["status"], "secret" in review["error"]) == ("failed", False)
    assert db.query(LiteratureReview).one().status == "failed"


def test_knowledge_graph(client, other_client, library):
    graph = client.get("/knowledge-graph")
    nodes = {n["id"]: n for n in graph["nodes"]}
    assert nodes["author:Alice Johnson"]["degree"] == 2
    assert nodes["dataset:CIFAR-10"]["degree"] == 4
    assert all(e["source"] in nodes and e["target"] in nodes for e in graph["edges"])
    datasets = client.get("/knowledge-graph", types="dataset")
    assert {n["type"] for n in datasets["nodes"]} == {"paper", "dataset"}
    small = client.get("/knowledge-graph", max_nodes=10)
    assert len(small["nodes"]) == 10
    one = client.get("/knowledge-graph", paper_id=library["bert"]["id"])
    assert sum(n["type"] == "paper" for n in one["nodes"]) == 1
    assert client.request("GET", "/knowledge-graph?types=planet").status_code == 422
    assert other_client.get("/knowledge-graph")["nodes"] == []


def test_citation_graph(client, library):
    graph = client.get("/citations/graph")
    edges = {(e["source"], e["target"]) for e in graph["edges"]}
    assert (library["vit"]["id"], library["fedavg"]["id"]) in edges
    assert (library["cnn"]["id"], library["vit"]["id"]) in edges
    external = {
        n["title"]: n["cited_by"] for n in graph["nodes"] if n["type"] == "external"
    }
    assert external["Gradient based learning applied to documents"] == 4
    assert "On computable numbers and machines" not in external
