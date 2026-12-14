import json

import pytest

from app.ai.llm import LLMError
from app.services.rag_service import INSUFFICIENT, clean_citations, renumber


def search(client, query, **body):
    return client.post("/search", {"query": query, **body})


def events(response) -> list[dict]:
    return [json.loads(x[6:]) for x in response.text.split("\n\n") if x.startswith("data:")]


def ask(client, question, **body) -> list[dict]:
    return events(client.request("POST", "/chat", 200, json={"question": question, **body}))


def test_search_finds_the_right_papers(client, library):
    found = search(client, "federated learning communication rounds")
    assert found["results"][0]["title"] == library["fedavg"]["title"]
    assert found["results"][0]["matches"][0]["page"] == 1
    scores = [r["score"] for r in found["results"]]
    assert scores == sorted(scores, reverse=True)
    # Characters with a meaning in tsquery syntax are harmless.
    search(client, "a & b | !(c) <-> 'd':*")


def test_search_filters(client, library):
    def titles(**filters):
        return {r["title"] for r in search(client, "accuracy", filters=filters)["results"]}

    assert titles(year_from=2022, year_to=2022) == {
        library["cnn"]["title"],
        library["fedvision"]["title"],
    }
    assert titles(author="Erin Black") == {library["cnn"]["title"]}
    assert titles(topic="Differential Privacy") == {library["fedvision"]["title"]}


def test_search_is_private_and_remembers_queries(client, other_client, library):
    assert search(other_client, "federated learning")["total"] == 0
    for _ in range(2):
        search(client, "federated learning")
    client.post("/search/similar", {"paper_id": library["vit"]["id"]})
    history = client.get("/search/history")
    assert [h["query"] for h in history] == ["federated learning"]
    assert history[0]["result_count"] > 0
    client.request("DELETE", "/search/history", 204)
    assert client.get("/search/history") == []


def test_saved_searches(client, other_client):
    body = {"name": "Edge", "query": "edge ai", "filters": {"year_from": 2020}}
    saved = client.post("/search/saved", body, expect=201)
    assert saved["filters"] == {"year_from": 2020}
    path = f"/search/saved/{saved['id']}"
    assert other_client.request("DELETE", path).status_code == 404
    client.request("DELETE", path, 204)
    assert client.get("/search/saved") == []


def test_related_papers(client, library):
    related = client.get(f"/papers/{library['fedavg']['id']}/related")
    assert related[0]["paper_id"] == library["fedvision"]["id"]
    assert "Federated Learning" in related[0]["shared"]["methods"]
    assert library["fedavg"]["id"] not in {r["paper_id"] for r in related}


def test_chat_streams_an_answer_with_verified_citations(client, library, fake_llm):
    fake_llm.answers = [
        "Federated learning saves communication [1][99]. It averages weights [2]."
    ]
    received = ask(client, "How does federated learning reduce communication?")
    kinds = [e["type"] for e in received]
    assert kinds[0] == "session"
    assert kinds[-1] == "final"
    assert kinds.count("token") > 1
    message = received[-1]["message"]
    assert "[99]" not in message["content"]
    assert [c["number"] for c in message["citations"]] == [1, 2]
    assert message["citations"][0]["title"]
    assert message["citations"][0]["page"] == 1
    assert 0 < message["confidence"] <= 1
    _, prompt = fake_llm.prompts[0]
    assert "<passages>" in prompt

    stored = client.get(f"/chat/{message['session_id']}")
    assert [m["role"] for m in stored["messages"]] == ["user", "assistant"]
    assert stored["messages"][1]["citations"] == message["citations"]


def test_follow_up_questions_see_the_conversation(client, library, fake_llm):
    fake_llm.answers = ["It averages weights [1].", "Because of rounds [1]."]
    first = ask(client, "How does federated averaging work?")
    ask(client, "Why is it slow?", session_id=first[0]["session_id"])
    _, prompt = fake_llm.prompts[1]
    assert "How does federated averaging work?" in prompt
    assert "It averages weights" in prompt


def test_chat_without_a_model_quotes_the_papers(client, library):
    message = ask(client, "What accuracy does the vision transformer reach?")[-1]["message"]
    assert message["mode"] == "evidence"
    assert message["citations"]
    assert "88.5%" in message["content"]


def test_chat_falls_back_when_the_model_fails(client, library, fake_llm):
    fake_llm.answers = [LLMError("quota exceeded")]
    message = ask(client, "What accuracy does the vision transformer reach?")[-1]["message"]
    assert message["mode"] == "evidence"
    assert message["citations"]


@pytest.mark.parametrize(
    "question",
    [
        "Summarize this paper",
        "What are these papers about?",
        "What problem does this paper solve?",
    ],
)
def test_questions_about_whole_papers_use_their_abstracts(client, library, question):
    message = ask(client, question)[-1]["message"]
    assert message["mode"] == "evidence"
    cited = {c["paper_id"] for c in message["citations"]}
    assert cited == {p["id"] for p in library.values()}
    assert {c["section"] for c in message["citations"]} == {"Abstract"}


def test_statements_of_the_papers_come_from_what_was_read(client, library):
    """Papers describe limitations without the word, so a search would miss them."""

    def stated(kind):
        return {
            p["id"]: {x["evidence"] for x in found}
            for p in library.values()
            if (found := client.get(f"/papers/{p['id']}/knowledge")[kind])
        }

    for question, kind in [
        ("Which limitations do the authors mention most often?", "limitations"),
        ("What future work do these papers suggest?", "future_work"),
        ("Which datasets are used, and for what?", "datasets"),
    ]:
        message = ask(client, question)[-1]["message"]
        expected = stated(kind)
        assert {c["paper_id"] for c in message["citations"]} == set(expected)
        for sentences in expected.values():
            assert any(sentence in message["content"] for sentence in sentences)

    # A question with a subject of its own keeps to the papers about that subject.
    title = library["cnn"]["title"]
    message = ask(client, f"What are the limitations of “{title}”?")[-1]["message"]
    assert message["citations"][0]["title"] == title
    cnn = stated("limitations")[library["cnn"]["id"]]
    assert any(sentence in message["content"] for sentence in cnn)


def test_general_questions_fall_back_to_the_key_passages(client, library, monkeypatch):
    monkeypatch.setattr("app.services.rag_service.is_relevant", lambda *_: False)
    paper = library["cnn"]["id"]
    message = ask(client, "How does the method work?", paper_ids=[paper])[-1]["message"]
    assert {c["paper_id"] for c in message["citations"]} == {paper}
    message = ask(client, "How does photosynthesis work?")[-1]["message"]
    assert message["content"] == INSUFFICIENT


def test_the_model_is_told_which_sentence_states_a_limitation(client, library, fake_llm):
    fake_llm.answers = ["It is costly [1]."]
    ask(client, "What are the limitations?", paper_ids=[library["cnn"]["id"]])
    _, prompt = fake_llm.prompts[0]
    found = client.get(f"/papers/{library['cnn']['id']}/knowledge")["limitations"]
    assert f"Limitation of this paper: {found[0]['evidence']}" in prompt


@pytest.mark.parametrize(
    "question",
    ["Which wine pairs with grilled salmon?", "What is the capital of Australia?"],
)
def test_chat_admits_missing_evidence(client, library, fake_llm, question):
    message = ask(client, question)[-1]["message"]
    assert message["content"] == INSUFFICIENT
    assert message["mode"] == "insufficient"
    assert message["confidence"] == 0
    assert fake_llm.prompts == []  # no evidence, so nothing is sent to the model


def test_answers_without_citations_are_marked(client, library, fake_llm):
    fake_llm.answers = ["Federated learning was invented on Mars."]
    message = ask(client, "Explain federated learning")[-1]["message"]
    assert "Unverified" in message["content"]
    assert message["confidence"] == 0


def test_chat_can_be_limited_to_papers(client, library, fake_llm):
    fake_llm.answers = ["Summary [1]."] * 2
    bert = library["bert"]["id"]
    message = ask(client, "Summarize this paper", paper_ids=[bert])[-1]["message"]
    assert {c["paper_id"] for c in message["citations"]} == {bert}

    collection = client.post("/collections", {"name": "QA"}, expect=201)["id"]
    client.post(f"/collections/{collection}/papers", {"paper_ids": [library["rag"]["id"]]})
    answer = ask(client, "Summarize the paper", collection_id=collection)[-1]["message"]
    assert {c["paper_id"] for c in answer["citations"]} == {library["rag"]["id"]}


def test_regenerate_replaces_the_last_answer(client, library, fake_llm):
    fake_llm.answers = ["First answer [1].", "Second answer [1]."]
    session = ask(client, "Explain federated learning")[0]["session_id"]
    response = client.request("POST", f"/chat/{session}/regenerate", 200, json={})
    assert events(response)[-1]["message"]["content"] == "Second answer [1]."
    messages = client.get(f"/chat/{session}")["messages"]
    assert [m["content"] for m in messages] == [
        "Explain federated learning",
        "Second answer [1].",
    ]


def test_chat_without_streaming(client, library):
    message = client.post("/chat/ask", {"question": "Explain federated learning"})
    assert message["citations"]
    assert message["suggestions"]


def test_conversations_can_be_managed(client, other_client, library):
    session = ask(client, "Explain federated learning")[0]["session_id"]
    assert client.get("/chat/history")[0]["title"] == "Explain federated learning"
    client.request("PATCH", f"/chat/{session}", 200, json={"title": "FL"})
    for method in ("GET", "DELETE"):
        assert other_client.request(method, f"/chat/{session}").status_code == 404
    other = {"question": "hi", "session_id": session}
    assert other_client.request("POST", "/chat", json=other).status_code == 404
    client.request("DELETE", f"/chat/{session}", 204)
    assert client.get("/chat/history") == []


@pytest.mark.parametrize(
    ("text", "available", "cleaned", "used"),
    [
        ("A [1, 3] and B [2].", 2, "A [1] and B [2].", [1, 2]),
        ("A [7].", 3, "A.", []),
        ("The range [0, 1] is used [2].", 2, "The range [0, 1] is used [2].", [2]),
        ("B [2] then A [1].", 2, "B [2] then A [1].", [2, 1]),
    ],
)
def test_clean_citations(text, available, cleaned, used):
    assert clean_citations(text, available) == (cleaned, used)


def test_renumber():
    assert renumber("B [2] then A [1], B again [2].", [2, 1]) == (
        "B [1] then A [2], B again [1]."
    )
