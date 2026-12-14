# The demo

The public demo is this website with a recorded library in the place of the server. It costs
nothing to host, because there is only a set of files. `npm run build:demo` makes it, and
[vercel.json](../vercel.json) tells Vercel how to publish it. When importing the repository
there, set **Root Directory** to `frontend`.

- `library/` holds the recording: the data behind every page, the PDFs and the exports.
- [src/demo](../src/demo) answers the website's requests from it. Filters, the graph and
  searches work in the browser. Questions get the answer that was recorded, changes are
  refused, and dates are moved so that the activity looks recent.

The answers, comparisons, review and research gaps were written by ResearchOS itself, with the
model named under Settings, AI. The account, its notes and its activity are made up.

## Record it again

Needed after a change in what the API returns. Start a ResearchOS that is only used for this,
with an AI model in `.env`, and download the papers below into a folder.

```bash
APP_ADDRESS=127.0.0.1:3100 docker compose -p resai-demo up -d --build
cd frontend
rm -r demo/library
node demo/seed.mjs <folder with the PDFs>
node demo/record.mjs
docker compose -p resai-demo down -v
```

The scripts wait when the AI model is busy. `record.mjs` can be stopped and started again; it
goes on with the next question.

## The papers

All are from the [ACL Anthology](https://aclanthology.org) and licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The PDFs are unchanged. The
recording contains passages, summaries and tables made from them.

- Devlin et al., 2019. [BERT: Pre-training of Deep Bidirectional Transformers for Language
  Understanding](https://aclanthology.org/N19-1423/)
- Gao et al., 2021. [SimCSE: Simple Contrastive Learning of Sentence
  Embeddings](https://aclanthology.org/2021.emnlp-main.552/)
- Karpukhin et al., 2020. [Dense Passage Retrieval for Open-Domain Question
  Answering](https://aclanthology.org/2020.emnlp-main.550/)
- Lewis et al., 2020. [BART: Denoising Sequence-to-Sequence Pre-training for Natural Language
  Generation, Translation, and Comprehension](https://aclanthology.org/2020.acl-main.703/)
- Li and Liang, 2021. [Prefix-Tuning: Optimizing Continuous Prompts for
  Generation](https://aclanthology.org/2021.acl-long.353/)
- Peters et al., 2018. [Deep Contextualized Word
  Representations](https://aclanthology.org/N18-1202/)
- Rajpurkar et al., 2016. [SQuAD: 100,000+ Questions for Machine Comprehension of
  Text](https://aclanthology.org/D16-1264/)
- Reimers and Gurevych, 2019. [Sentence-BERT: Sentence Embeddings using Siamese
  BERT-Networks](https://aclanthology.org/D19-1410/)
