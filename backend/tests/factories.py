"""Small but realistic PDFs, generated on the fly."""

from dataclasses import dataclass, field

import fitz


@dataclass
class PaperSpec:
    title: str
    authors: str
    year: int
    abstract: str
    sections: dict[str, str] = field(default_factory=dict)
    references: list[str] = field(default_factory=list)
    doi: str | None = None


def make_pdf(spec: PaperSpec) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    top = 60.0

    def write(text: str, size: float, bold: bool = False, gap: float = 8) -> None:
        nonlocal page, top
        font = "hebo" if bold else "helv"
        for _ in range(2):
            box = fitz.Rect(60, top, 535, 780)
            left = page.insert_textbox(box, text, fontsize=size, fontname=font)
            if left >= 0:
                top += box.height - left + gap
                return
            page, top = doc.new_page(), 60.0
        raise AssertionError("A paragraph does not fit on one page")

    write(spec.title, 18, bold=True, gap=10)
    write(spec.authors, 11, gap=10)
    if spec.doi:
        write(f"doi: {spec.doi}", 8)
    write(f"Published {spec.year}", 8)
    write("Abstract", 12, bold=True)
    write(spec.abstract, 10)
    for number, (name, text) in enumerate(spec.sections.items(), 1):
        write(f"{number} {name}", 12, bold=True)
        for paragraph in text.split("\n\n"):
            write(" ".join(paragraph.split()), 10)
    if spec.references:
        write("References", 12, bold=True)
        for number, reference in enumerate(spec.references, 1):
            write(f"[{number}] {reference}", 9, gap=4)
    data = doc.tobytes()
    doc.close()
    return data


def _ref(authors: str, title: str, year: int) -> str:
    return f"{authors}. {title}. In Proceedings of Testing, {year}."


_FEDAVG = "Communication Efficient Federated Averaging for Edge Devices"
_VIT = "Vision Transformers for Image Classification at Scale"
_SHARED = _ref(
    "Y. LeCun and L. Bottou", "Gradient based learning applied to documents", 1998
)

PAPERS: dict[str, PaperSpec] = {
    "fedavg": PaperSpec(
        title=_FEDAVG,
        authors="Alice Johnson, Bob Smith",
        year=2018,
        doi="10.1234/fedavg.2018",
        abstract=(
            "Training models on mobile devices is difficult because data cannot leave the "
            "device. We propose FedEdge, a federated learning algorithm that reduces "
            "communication rounds. Experiments on CIFAR-10 show that federated learning "
            "reaches an accuracy of 91.2% with far less communication."
        ),
        sections={
            "Introduction": (
                "Federated learning trains a shared model without collecting data. "
                "However, communication cost remains the main bottleneck. "
                "In this paper we aim to reduce the number of communication rounds."
            ),
            "Methods": (
                "FedEdge uses federated learning with a convolutional neural network on "
                "each client. Every client runs several epochs of stochastic gradient "
                "descent with a learning rate of 0.01 and a batch size of 32. "
                "The server averages the client weights after each round."
            ),
            "Results": (
                "On CIFAR-10 the convolutional neural network reaches an accuracy of "
                "91.2% after 50 rounds. Image classification on MNIST reaches an "
                "accuracy of 99.1%."
            ),
            "Limitations": (
                "Our method suffers from high communication cost when many clients take "
                "part. The energy consumption of battery powered devices was not measured."
            ),
            "Conclusion": (
                "In future work, we plan to study energy consumption on real devices."
            ),
        },
        references=[_SHARED, _ref("A. Turing", "On computable numbers and machines", 1936)],
    ),
    "vit": PaperSpec(
        title=_VIT,
        authors="Carol White, David Lee, Alice Johnson",
        year=2021,
        abstract=(
            "We present a study of the vision transformer for image classification. "
            "The Vision Transformer outperforms the convolutional neural network on "
            "ImageNet with an accuracy of 88.5%."
        ),
        sections={
            "Introduction": (
                "Image classification has long been dominated by convolutional networks. "
                "However, it remains challenging to model long range dependencies. "
                "In this work we study whether a pure vision transformer can replace them."
            ),
            "Methods": (
                "The vision transformer splits an image into patches and applies "
                "self-attention. It is pre-trained on a large dataset with the Adam "
                "optimizer and a learning rate warm-up."
            ),
            "Results": (
                "The Vision Transformer outperforms the convolutional neural network on "
                "ImageNet. It reaches an accuracy of 88.5% on ImageNet and 97.9% on "
                "CIFAR-10."
            ),
            "Limitations": (
                "Our approach requires large amounts of training data. The high "
                "computational cost of training limits its use on edge devices."
            ),
            "Conclusion": (
                "Future work should explore vision transformers for object detection."
            ),
        },
        references=[_SHARED, _ref("Alice Johnson and Bob Smith", _FEDAVG, 2018)],
    ),
    "cnn": PaperSpec(
        title="Revisiting Convolutional Networks with Small Training Sets",
        authors="Erin Black, Frank Green",
        year=2022,
        abstract=(
            "We demonstrate that convolutional networks remain strong when data is "
            "limited. The convolutional neural network outperforms the vision "
            "transformer on CIFAR-10 when only small training sets are available."
        ),
        sections={
            "Introduction": (
                "Transformers need large datasets. However, many applications lack "
                "labelled data. This paper investigates image classification with "
                "small training sets."
            ),
            "Methods": (
                "We train a convolutional neural network and a vision transformer on "
                "subsets of CIFAR-10 with the same training budget of 100 epochs."
            ),
            "Results": (
                "The convolutional neural network outperforms the vision transformer on "
                "CIFAR-10 and reaches an accuracy of 84.0% with ten percent of the data."
            ),
            "Limitations": (
                "Our study is limited to small images. The computational cost of the "
                "search over hyperparameters is high."
            ),
            "Conclusion": "We plan to extend the study to ImageNet in future work.",
        },
        references=[_ref("Carol White and David Lee", _VIT, 2021), _SHARED],
    ),
    "fedvision": PaperSpec(
        title="Federated Learning for Private Medical Imaging",
        authors="Grace Hall, Bob Smith",
        year=2022,
        abstract=(
            "Hospitals cannot share images because of privacy rules. We introduce a "
            "federated learning system for medical imaging that protects patients with "
            "differential privacy."
        ),
        sections={
            "Introduction": (
                "Medical images are private. However, accurate models need data from "
                "many hospitals. Our goal is to train with federated learning while "
                "keeping the images local."
            ),
            "Methods": (
                "The system combines federated learning with differential privacy and "
                "trains a convolutional neural network for image classification."
            ),
            "Results": (
                "The federated model reaches an accuracy of 86.3% on CIFAR-10, close to "
                "central training."
            ),
            "Limitations": (
                "Our system suffers from high communication cost between hospitals. "
                "Our approach also has a high computational cost on hospital hardware."
            ),
            "Conclusion": (
                "In future work, we will study communication efficiency across hospitals."
            ),
        },
        references=[_ref("Alice Johnson and Bob Smith", _FEDAVG, 2018), _SHARED],
    ),
    "bert": PaperSpec(
        title="Compact Language Models for Question Answering",
        authors="Henry Ford, Irene Adler",
        year=2020,
        abstract=(
            "We introduce TinyQA, a compact BERT model for question answering. TinyQA "
            "reaches an F1 score of 82.1 on SQuAD with a tenth of the parameters."
        ),
        sections={
            "Introduction": (
                "Language models are large. However, memory is limited on phones. "
                "This paper addresses question answering with compact models."
            ),
            "Methods": (
                "TinyQA applies knowledge distillation to BERT. The student is trained "
                "for 3 epochs with a learning rate of 0.0001."
            ),
            "Results": "TinyQA reaches an F1 score of 82.1 on SQuAD and runs in 12 ms.",
            "Limitations": (
                "Our model does not generalize to languages other than English. "
                "The computational cost of distillation is high."
            ),
            "Conclusion": "Future work will extend TinyQA to other languages.",
        },
        references=[
            _ref("J. Devlin and M. Chang", "Deep bidirectional pre-training", 2019)
        ],
    ),
    "rag": PaperSpec(
        title="Retrieval Augmented Generation for Open Domain Questions",
        authors="Jack Stone, Irene Adler",
        year=2023,
        abstract=(
            "We present a retrieval-augmented generation system for question answering. "
            "Retrieval-augmented generation reduces hallucinated answers on Natural "
            "Questions."
        ),
        sections={
            "Introduction": (
                "Language models invent facts. However, retrieval can ground them. "
                "Our goal is reliable question answering with cited sources."
            ),
            "Methods": (
                "A BERT retriever selects passages and a generator writes the answer "
                "using retrieval-augmented generation."
            ),
            "Results": (
                "The system reaches an F1 score of 55.7 on Natural Questions and 79.4 on "
                "SQuAD."
            ),
            "Limitations": (
                "Our system does not scale to very large corpora without high memory "
                "cost. Retrieval adds latency."
            ),
            "Conclusion": "We plan to study multilingual question answering.",
        },
        references=[
            _ref("J. Devlin and M. Chang", "Deep bidirectional pre-training", 2019)
        ],
    ),
}
