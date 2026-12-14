"""Known names in the research literature, mapped to one canonical spelling.

The lists make extraction precise without a model. Names that are not listed are still
found through sentence patterns ("the XYZ dataset", "we propose XYZ").

Each line is ``Canonical: alias | alias``. Acronyms and CamelCase aliases are matched
case-sensitively so that ordinary words are not mistaken for them; phrases are not.
"""

import re

_METHODS = """
Convolutional Neural Network: CNN | CNNs | ConvNet | ConvNets | convolutional neural networks | convolutional network | convolutional networks
Recurrent Neural Network: RNN | RNNs | recurrent neural networks | recurrent network | recurrent networks
LSTM: LSTMs | long short-term memory
GRU: GRUs | gated recurrent unit | gated recurrent units
Transformer: transformer | transformers | transformer-based
Vision Transformer: ViT | ViTs | vision transformers
Mamba: Mamba
State Space Model: state space models | state-space model | state-space models
BERT: BERT
RoBERTa: RoBERTa
GPT: GPT-2 | GPT-3 | GPT-4
T5: T5
Large Language Model: LLM | LLMs | large language models
ResNet: ResNets | ResNet-18 | ResNet-34 | ResNet-50 | ResNet-101 | ResNet-152 | residual network | residual networks
VGG: VGG-16 | VGG-19 | VGG16 | VGG19
Inception: Inception | GoogLeNet
MobileNet: MobileNets | MobileNetV2 | MobileNetV3
EfficientNet: EfficientNets
DenseNet: DenseNets
U-Net: UNet
YOLO: YOLOv3 | YOLOv4 | YOLOv5 | YOLOv7 | YOLOv8
Faster R-CNN: Mask R-CNN | R-CNN
Generative Adversarial Network: GAN | GANs | generative adversarial networks
Variational Autoencoder: VAE | VAEs | variational autoencoders
Autoencoder: autoencoder | autoencoders | auto-encoder
Diffusion Model: diffusion models | DDPM
Graph Neural Network: GNN | GNNs | graph neural networks
Graph Convolutional Network: GCN | GCNs | graph convolutional networks
Graph Attention Network: graph attention networks
Multilayer Perceptron: MLP | MLPs | multi-layer perceptron
Deep Neural Network: DNN | DNNs | deep neural networks
Spiking Neural Network: SNN | SNNs | spiking neural networks
Support Vector Machine: SVM | SVMs | support vector machines
Random Forest: random forests
Decision Tree: decision trees
XGBoost: XGBoost
Gradient Boosting: LightGBM | CatBoost
Logistic Regression: logistic regression
Linear Regression: linear regression
k-Nearest Neighbors: KNN | k-NN | k-nearest neighbors | k-nearest neighbor
k-Means: k-means | K-means | K-Means
Naive Bayes: naive bayes
Gaussian Process: gaussian processes
Principal Component Analysis: PCA
Reinforcement Learning: deep reinforcement learning | DRL
Q-Learning: Q-learning | DQN | deep Q-network
PPO: proximal policy optimization
Federated Learning: FedAvg | federated averaging
Split Learning: split learning
Transfer Learning: transfer learning
Few-Shot Learning: few-shot learning | zero-shot learning
Meta-Learning: meta-learning | MAML
Contrastive Learning: SimCLR | MoCo
Self-Supervised Learning: self-supervised learning | self-supervision
Semi-Supervised Learning: semi-supervised learning
Active Learning: active learning
Continual Learning: lifelong learning
Multi-Task Learning: multi-task learning | multitask learning
Knowledge Distillation: DistilBERT
Quantization: quantization | quantization-aware training
Pruning: network pruning | model pruning | weight pruning | structured pruning
Neural Architecture Search: NAS
LoRA: low-rank adaptation
QLoRA: QLoRA
Retrieval-Augmented Generation: RAG | retrieval-augmented generation | retrieval augmented generation
Self-Attention: self-attention | multi-head attention | scaled dot-product attention
Attention Mechanism: attention mechanisms | additive attention
Mixture of Experts: MoE | mixture-of-experts
Prompt Engineering: chain-of-thought | in-context learning
word2vec: Word2Vec | skip-gram
GloVe: GloVe
CLIP: CLIP
Differential Privacy: differentially private
Homomorphic Encryption: homomorphic encryption
Blockchain: blockchain
Genetic Algorithm: genetic algorithms
Particle Swarm Optimization: PSO
Bayesian Optimization: bayesian optimization
Topic Modeling: LDA | latent dirichlet allocation | topic modelling
"""

_DATASETS = """
ImageNet: ImageNet-1K | ILSVRC
CIFAR-10: CIFAR10
CIFAR-100: CIFAR100
MNIST: MNIST
Fashion-MNIST: FashionMNIST
FEMNIST: FEMNIST
EMNIST: EMNIST
SVHN: SVHN
MS COCO: MS-COCO | COCO
Pascal VOC: PASCAL VOC
Cityscapes: Cityscapes
KITTI: KITTI
CelebA: CelebA
LFW: LFW
ADE20K: ADE20K
Kinetics: Kinetics-400 | Kinetics-600
UCF101: UCF-101
SQuAD: SQuAD
GLUE: GLUE
SuperGLUE: SuperGLUE
MultiNLI: MNLI
SST-2: SST
IMDb: IMDB
AG News: AG News
WMT 2014: WMT14 | WMT'14
WMT 2016: WMT16
Penn Treebank: PTB
WikiText: WikiText-2 | WikiText-103
CoNLL-2003: CoNLL 2003
Natural Questions: natural questions
TriviaQA: TriviaQA
HotpotQA: HotpotQA
MS MARCO: MS-MARCO
BEIR: BEIR
MMLU: MMLU
GSM8K: GSM8K
HumanEval: HumanEval
CNN/Daily Mail: CNN/DailyMail
Common Crawl: common crawl
LibriSpeech: LibriSpeech
TIMIT: TIMIT
AudioSet: AudioSet
MIMIC-III: MIMIC
CheXpert: CheXpert
ChestX-ray14: ChestX-ray14
Cora: Cora
Citeseer: CiteSeer
PubMed: PubMed
OGB: OGB
MovieLens: MovieLens
Sentiment140: Sentiment140
NSL-KDD: NSL-KDD
CICIDS2017: CIC-IDS2017
UNSW-NB15: UNSW-NB15
Google Cluster Trace: google cluster traces
Alibaba Cluster Trace: alibaba trace
"""

_METRICS = """
Accuracy: accuracy | top-1 accuracy | top-5 accuracy
Precision: precision
Recall: recall
F1 Score: F1 | F1-score | F-score | F-measure
AUC: AUROC | ROC-AUC | area under the curve
BLEU: BLEU
ROUGE: ROUGE-L | ROUGE-1 | ROUGE-2
METEOR: METEOR
Perplexity: perplexity
mAP: mean average precision
IoU: mIoU | intersection over union
Dice Coefficient: dice score
FID: FID
PSNR: PSNR
SSIM: SSIM
RMSE: root mean squared error | root mean square error
MAE: mean absolute error
MSE: mean squared error
MAPE: MAPE
R²: R2 | coefficient of determination
Word Error Rate: WER
Exact Match: exact match
MRR: mean reciprocal rank
NDCG: nDCG
Latency: latency | inference time | response time
Throughput: throughput
Energy Consumption: power consumption
FLOPs: FLOPS | MACs
Parameter Count: number of parameters
Memory Usage: memory footprint | peak memory
Communication Cost: communication overhead | communication rounds
Error Rate: top-1 error | top-5 error
Makespan: makespan
"""

_TASKS = """
Image Classification: image recognition
Object Detection: object detection
Semantic Segmentation: image segmentation
Medical Imaging: medical image analysis | medical image segmentation
Face Recognition: face verification
Image Generation: image synthesis | text-to-image
Action Recognition: video understanding
Machine Translation: neural machine translation
Question Answering: reading comprehension
Text Classification: document classification
Sentiment Analysis: sentiment analysis
Summarization: text summarization | abstractive summarization | summarization
Named Entity Recognition: NER
Language Modeling: language modelling | language understanding
Information Retrieval: dense retrieval | passage retrieval
Speech Recognition: speech recognition
Recommendation: recommender system | recommender systems | recommendation system
Anomaly Detection: intrusion detection
Time Series Forecasting: time-series forecasting
Node Classification: link prediction
Resource Scheduling: task scheduling | job scheduling | resource allocation
Computation Offloading: task offloading
Edge Computing: mobile edge computing | edge intelligence | edge AI
Cloud Computing: cloud computing
Internet of Things: IoT
Autonomous Driving: self-driving
Robotics: robotic manipulation | robot learning | robot navigation
Drug Discovery: molecular property prediction
Code Generation: program synthesis
Model Compression: model compression
Privacy Preservation: privacy-preserving | data privacy
"""


class Matcher:
    """Finds vocabulary entries in text and reports their canonical names."""

    def __init__(self, vocabulary: str) -> None:
        self._exact: dict[str, str] = {}
        self._folded: dict[str, str] = {}
        for line in vocabulary.strip().splitlines():
            canonical, aliases = (part.strip() for part in line.split(":", 1))
            for alias in (canonical, *(a.strip() for a in aliases.split("|"))):
                distinctive = re.search(r"[A-Z].*[A-Z]|\d", alias) and " " not in alias
                if distinctive or not (alias.islower() or " " in alias):
                    self._exact[alias] = canonical
                else:
                    self._folded[alias.lower()] = canonical
        self._exact_re = self._compile(self._exact)
        self._folded_re = self._compile(self._folded, re.I)

    @staticmethod
    def _compile(aliases: dict[str, str], flags: int = 0) -> re.Pattern[str]:
        body = "|".join(re.escape(a) for a in sorted(aliases, key=len, reverse=True))
        return re.compile(rf"(?<![\w-])(?:{body})(?!\w)", flags)

    def find(self, text: str) -> list[tuple[int, int, str]]:
        """(start, end, canonical name) for every mention, in text order."""
        found = [
            (m.start(), m.end(), self._folded[m.group(0).lower()])
            for m in self._folded_re.finditer(text)
        ]
        taken = [(start, end) for start, end, _ in found]
        for m in self._exact_re.finditer(text):
            if not any(m.start() < end and start < m.end() for start, end in taken):
                found.append((m.start(), m.end(), self._exact[m.group(0)]))
        return sorted(found)

    def canonical(self, name: str) -> str | None:
        """Canonical spelling when the whole string is a known name."""
        name = name.strip()
        return self._exact.get(name) or self._folded.get(name.lower())


METHOD_MATCHER = Matcher(_METHODS)
DATASET_MATCHER = Matcher(_DATASETS)
METRIC_MATCHER = Matcher(_METRICS)
TASK_MATCHER = Matcher(_TASKS)
