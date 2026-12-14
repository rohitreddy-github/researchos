"""The AI building blocks on their own: providers, parsing, chunking, extraction, topics."""

import json
import uuid

import fitz
import httpx
import numpy as np
import pytest

from app.ai import llm as llm_module
from app.ai.chunking import chunk_blocks
from app.ai.extraction import Sentence, extract_knowledge
from app.ai.gaps import (
    Analysis,
    ClaimFact,
    Evidence,
    MissingPair,
    PaperFacts,
    _draft_questions,
    _pair_gaps,
    find_contradictions,
    mine_themes,
)
from app.ai.llm import (
    LLM,
    GeminiProvider,
    LLMError,
    OpenAICompatibleProvider,
    parse_json_object,
)
from app.ai.pdf import Block, ParsedDocument, _parse_references, parse_pdf
from app.ai.pdf import _Line as Line
from app.ai.text import split_sentences, strip_reference_marks
from app.ai.topics import TopicInput, cluster_papers
from app.core.config import settings
from tests.factories import PAPERS, make_pdf

USER = uuid.uuid4()


# --- Providers -------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    monkeypatch.setattr(llm_module.time, "sleep", lambda _: None)


def gemini(handler) -> GeminiProvider:
    return GeminiProvider(httpx.MockTransport(handler))


def reply(text: str) -> dict:
    thought = {"text": "thinking...", "thought": True}
    return {"candidates": [{"content": {"parts": [thought, {"text": text}]}}]}


def test_gemini_request_and_reply(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_API_KEY", "test-key")
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=reply('{"a": 1}'))

    answer = LLM(gemini(handler)).json("system", "prompt", user_id=USER, feature="test")
    assert answer == {"a": 1}
    body = json.loads(seen[0].content)
    assert body["systemInstruction"]["parts"][0]["text"] == "system"
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert seen[0].headers["x-goog-api-key"] == "test-key"
    assert "test-key" not in str(seen[0].url)


def test_gemini_streaming():
    chunks = "".join(f"data: {json.dumps(reply(t))}\r\n\r\n" for t in ("Hel", "lo"))
    provider = gemini(lambda _: httpx.Response(200, text=chunks))
    assert list(provider.stream("s", "p")) == ["Hel", "lo"]


def test_temporary_provider_errors_are_retried():
    answers = [
        httpx.Response(503),
        httpx.Response(429),
        httpx.Response(200, json=reply("ok")),
    ]
    provider = gemini(lambda _: answers.pop(0))
    assert provider.complete("s", "p", json_mode=False) == "ok"


def test_streams_are_retried_before_the_first_word():
    answers = [
        httpx.Response(503),
        httpx.Response(200, text=f"data: {json.dumps(reply('ok'))}\n\n"),
    ]
    provider = gemini(lambda _: answers.pop(0))
    assert list(provider.stream("s", "p")) == ["ok"]


def test_permanent_provider_errors_are_not_retried():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(400, json={"error": {"message": "API key not valid"}})

    with pytest.raises(LLMError, match=r"HTTP 400\. API key not valid"):
        gemini(handler).complete("s", "p", json_mode=False)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "handler",
    [
        lambda _: httpx.Response(200, text="<html>proxy login</html>"),
        lambda _: httpx.Response(200, json={"candidates": []}),
        lambda _: (_ for _ in ()).throw(httpx.ConnectError("no route")),
    ],
)
def test_unusable_replies_become_llm_errors(handler):
    with pytest.raises(LLMError):
        LLM(gemini(handler)).text("s", "p", user_id=USER, feature="test")


def test_broken_streams_become_llm_errors():
    for response in (httpx.Response(500), httpx.Response(200, text="data: {broken\n\n")):
        provider = gemini(lambda _, r=response: r)
        with pytest.raises(LLMError):
            list(LLM(provider).stream("s", "p", user_id=USER, feature="test"))


def test_openai_compatible_provider():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert [m["role"] for m in body["messages"]] == ["system", "user"]
        if body.get("stream"):
            deltas = [{"role": "assistant"}, {"content": "He"}, {"content": "y"}]
            events = [{"choices": [{"delta": d}]} for d in deltas]
            lines = "".join(f"data: {json.dumps(e)}\n\n" for e in events)
            return httpx.Response(200, text=f"{lines}data: [DONE]\n\n")
        assert request.headers["authorization"] == "Bearer k"
        return httpx.Response(200, json={"choices": [{"message": {"content": "Hi"}}]})

    transport = httpx.MockTransport(handler)
    provider = OpenAICompatibleProvider("openai", "https://x/v1/", "m", "k", transport)
    assert provider.complete("s", "p", json_mode=True) == "Hi"
    assert "".join(provider.stream("s", "p")) == "Hey"


def test_provider_selection(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    assert llm_module._build() is None
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "k")
    assert llm_module._build().label.startswith("openai/")
    monkeypatch.setattr(settings, "GOOGLE_API_KEY", "k")
    assert llm_module._build().label.startswith("gemini/")
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    assert llm_module._build().label.startswith("ollama/")
    monkeypatch.setattr(settings, "LLM_PROVIDER", "anthropic")
    assert llm_module._build() is None  # selected, but there is no key


def test_parse_json_object():
    assert parse_json_object('```json\n{"a": [1]}\n```') == {"a": [1]}
    assert parse_json_object('Sure! {"a": 1} Hope this helps.') == {"a": 1}
    for text in ("no json", '{"a": }', "[1, 2]"):
        with pytest.raises(LLMError):
            parse_json_object(text)


# --- Text and chunks -------------------------------------------------------------------


def test_sentences_survive_abbreviations_and_numbers():
    sentences = [
        "We follow Smith et al. (2019).",
        "Accuracy is 91.2% (Fig. 3).",
        "It works, e.g. on MNIST.",
    ]
    assert split_sentences(" ".join(sentences)) == sentences


def test_reference_marks_of_the_paper_are_removed():
    assert strip_reference_marks("As shown [3, 12], it works [4].") == (
        "As shown, it works."
    )


def test_chunks_overlap_and_respect_sections():
    words = [f"w{i}" for i in range(100)]
    blocks = [
        Block(" ".join(words[:60]), 1, "Introduction"),
        Block(" ".join(words[60:]), 2, "Introduction"),
        Block(" ".join(["m"] * 30), 2, "Methods"),
        Block("tiny caption", 3, "Figure"),
    ]
    chunks = chunk_blocks(blocks, size=50, overlap=10)
    assert [c.index for c in chunks] == list(range(len(chunks)))
    intro = [c for c in chunks if c.section == "Introduction"]
    assert [c.text.split()[0] for c in intro] == ["w0", "w40", "w80"]
    assert [c.page for c in intro] == [1, 1, 2]
    assert chunks[-1].section == "Methods"
    assert chunks[-1].text.endswith("tiny caption")
    with pytest.raises(ValueError, match="overlap"):
        chunk_blocks(blocks, size=10, overlap=10)


def test_headings_set_by_latex(tmp_path):
    """The number and title of a heading arrive as two lines, and tables have headers."""
    doc = fitz.open()
    page = doc.new_page()

    def put(x: float, y: float, text: str, size: float = 10, font: str = "helv") -> None:
        page.insert_text((x, y), text, fontsize=size, fontname=font)

    put(60, 60, "A Paper Set by LaTeX", 17, "hebo")
    for y, number, title, text in [
        (120, "1", "Introduction", "Attention replaces recurrence in this network."),
        (160, "2", "Training", "We train on eight processors for twelve hours."),
        (200, "2.1", "Optimizer and Schedule", "Adam was used with a warm-up phase."),
        (240, "3", "Why Attention Works", "Distant words are one step apart."),
    ]:
        put(60, y, number, 12, "hebo")
        put(90, y, title, 12, "hebo")
        put(60, y + 16, text)
    put(60, 300, "Method", font="hebo")
    put(200, 300, "Results", font="hebo")
    put(60, 316, "Scores are averaged over five seeds and reported with deviations.")
    path = tmp_path / "latex.pdf"
    doc.save(path)

    blocks = [b for b in parse_pdf(str(path)).blocks if b.section]
    assert [(b.section, b.text.split()[0]) for b in blocks[:4]] == [
        ("Introduction", "Attention"),
        ("Training", "We"),
        ("Training", "Adam"),  # a subsection belongs to the section around it
        ("Why Attention Works", "Distant"),
    ]
    assert {b.section for b in blocks[4:]} == {"Why Attention Works"}


def lines(*texts: str) -> list:
    return [Line(text=t, page=1, size=9, peak_size=9, bold=False, top=0.5) for t in texts]


def test_reference_styles():
    numbered = _parse_references(
        lines(
            "[1] A. Vaswani, N. Shazeer, and P. Uszkoreit. Attention is all you",
            "need. In NIPS, 2017.",
            '[2] K. He and X. Zhang, "Deep residual learning for image recognition," 2016.',
        )
    )
    assert [r.title for r in numbered] == [
        "Attention is all you need",
        "Deep residual learning for image recognition",
    ]
    assert [r.year for r in numbered] == [2017, 2016]
    (doi,) = _parse_references(
        lines("[1] A. Author. Some long title here. doi:10.1000/XYZ.5, 2011.")
    )
    assert doi.doi == "10.1000/xyz.5"
    # The venue on a line of its own belongs to the work above it.
    (work,) = _parse_references(
        lines(
            "Samuel R. Bowman and Gabor Angeli. 2015. A large annotated corpus for",
            "learning natural language inference.",
            "In Proceedings of the 2015 Conference on Empirical Methods in Natural",
            "Language Processing. Association for Computational Linguistics.",
        )
    )
    assert work.title.startswith("A large annotated corpus")
    # Broken page ranges look like numbers of a list; a year alone ends no entry.
    initials_first = _parse_references(
        lines(
            "E. Brill, S. Dumais, and M. Banko. 2002. An analysis of a question answering",
            "system. In Empirical Methods in Natural Language Processing, pages 257-",
            "264.",
            "D. Chen, J. Bolton, and C.",
            "D. Manning. 2016.",
            "Reading Comprehension of daily news. In ACL, pages 2358-",
            "367.",
            "P. Clark and O. Etzioni. 2016. My computer is an honor student. AI Mag., 5-",
            "12.",
        )
    )
    assert [r.title for r in initials_first] == [
        "An analysis of a question answering system",
        "Reading Comprehension of daily news",
        "My computer is an honor student",
    ]


# --- Extraction ------------------------------------------------------------------------


@pytest.fixture
def parsed(tmp_path) -> ParsedDocument:
    path = tmp_path / "paper.pdf"
    path.write_bytes(make_pdf(PAPERS["fedavg"]))
    return parse_pdf(str(path))


def test_model_extraction_must_quote_the_paper(parsed, fake_llm):
    real = "The server averages the client weights after each round."
    fake_llm.answers = [
        json.dumps(
            {
                "summary": "A model-written summary.",
                "methods": [
                    {"name": "Weight Averaging", "description": "x", "evidence": real},
                    {"name": "Quantum Annealing", "evidence": "We use quantum annealing."},
                ],
                "limitations": [
                    {"description": "Invented weakness", "evidence": "It is a bad idea."}
                ],
                "datasets": "not a list",
                "claims": [{"winner": "FedEdge", "loser": "SGD", "evidence": real}],
            }
        )
    ]
    knowledge = extract_knowledge(parsed, llm_module.get_llm(), USER)
    names = {m.name for m in knowledge.methods}
    assert knowledge.mode == "llm"
    assert "Weight Averaging" in names
    assert "Quantum Annealing" not in names
    assert "Federated Learning" in names  # found by the rules, still there
    assert not any("Invented" in x.description for x in knowledge.limitations)
    assert {"CIFAR-10", "MNIST"} <= {d.name for d in knowledge.datasets}


def test_extraction_survives_model_errors(parsed, fake_llm):
    fake_llm.answers = [LLMError("down")]
    knowledge = extract_knowledge(parsed, llm_module.get_llm(), USER)
    assert knowledge.mode == "evidence"
    assert knowledge.methods


def test_statements_about_solutions_are_not_limitations():
    from app.ai.extraction import _find_claims, _find_limitations

    def sentences(*texts):
        return [Sentence(t, 1, "Discussion") for t in texts]

    found = _find_limitations(
        sentences(
            "To address this limitation, we add a memory.",
            "Our approach suffers from high memory consumption on long inputs.",
        )
    )
    assert [x.description[:12] for x in found] == ["Our approach"]
    claims = _find_claims(
        sentences("It is unclear whether BERT outperforms the LSTM on this task.")
    )
    assert claims == []


# --- Topics and gaps -------------------------------------------------------------------


def test_topics_are_separated_and_labelled():
    rng = np.random.default_rng(0)

    def paper(index: int, axis: int, text: str, tag: str) -> TopicInput:
        vector = rng.normal(0, 0.05, 8)
        vector[axis] += 1
        return TopicInput(str(index), text, vector / np.linalg.norm(vector), [tag])

    vision = [
        paper(i, 0, "image pixels convolution", "Image Classification") for i in range(3)
    ]
    speech = [
        paper(i + 3, 1, "audio speech phonemes", "Speech Recognition") for i in range(3)
    ]
    clusters = cluster_papers(vision + speech)
    assert {c.label for c in clusters} == {"Image Classification", "Speech Recognition"}
    assert {frozenset(c.paper_ids) for c in clusters} == {
        frozenset("012"),
        frozenset("345"),
    }
    assert cluster_papers([]) == []


def test_contradictions_need_opposite_claims():
    def claim(winner: str, loser: str, paper: str) -> ClaimFact:
        return ClaimFact(winner, loser, Evidence(paper, "T", 1, f"{winner} beats {loser}."))

    claims = [claim("A", "B", "p1"), claim("B", "A", "p2"), claim("A", "C", "p3")]
    (found,) = find_contradictions(claims)
    assert {found.first, found.second} == {"A", "B"}


@pytest.mark.parametrize(
    ("kind", "title", "question"),
    [
        (
            "dataset",
            "LoRA has not been studied on SQuAD",
            "How does LoRA perform on SQuAD,",
        ),
        (
            "task",
            "LoRA has not been studied for Image Captioning",
            "How does LoRA perform on Image Captioning,",
        ),
    ],
)
def test_missing_combinations_read_well(kind, title, question):
    seen = Evidence("1", "A paper", 1, "We use it for Image Captioning on SQuAD.")
    name = title.split(" on ")[-1].split(" for ")[-1]
    facts = {f"{kind}s": {name: seen} if kind == "dataset" else [name]}
    papers = [
        PaperFacts("1", "First", 2021, "", methods={"LoRA": seen}),
        PaperFacts("2", "Second", 2022, "", contributions=[seen], **facts),
    ]
    analysis = Analysis(2, [], {}, [MissingPair("LoRA", name, kind, 8.0)], [], [], [], [])
    (gap,) = _pair_gaps(papers, analysis)
    assert gap.title == title
    assert _draft_questions(gap, papers)[0].question.startswith(question)


def test_similar_statements_form_one_theme():
    def embed(texts):
        return np.array([[1.0, 0.0] if "labels" in t else [0.0, 1.0] for t in texts])

    statements = [
        Evidence("p1", "T", 1, "The method needs many labels."),
        Evidence("p2", "T", 4, "Expert labels are rare."),
        Evidence("p3", "T", 2, "Robots fall over."),
    ]
    themes = mine_themes(statements, embed)
    assert [(t.name, t.paper_ids) for t in themes] == [("Labels", ["p1", "p2"])]


def test_statements_without_a_subject_form_no_theme():
    statements = [
        Evidence(
            "p1", "T", 1, "We plan to investigate this approach further in future work."
        ),
        Evidence("p2", "T", 4, "We will investigate this further in future research."),
    ]
    assert mine_themes(statements, lambda texts: np.ones((len(texts), 1))) == []
