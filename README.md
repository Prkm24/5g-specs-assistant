# 5G specs assistant

**[Try the live demo](https://5g-specs-assistant-ad8hc5qmdnpclaed2ormwn.streamlit.app/)** (it may take a minute to wake up)

Ask a 5G question in everyday words and get a short answer from the 3GPP standards, with the exact clauses
it came from. If the loaded specs don't cover the question, it says so instead of guessing.

> **What happens when a phone loses connection during a handover?**
>
> If timer T304 runs out before the handover completes, the phone starts connection re-establishment
> (TS 38.331, clause 5.3.5.8.3). If it can't find a suitable cell before T311 runs out, it goes idle
> (clause 5.3.7.6).
>
> *Shortened from a real answer.*

The 3GPP specs run to thousands of pages, and finding a rule means knowing both the right document and its
wording: "loses connection" is "radio link failure". This project handles that search and makes the answer
easy to check.

## How it works

```mermaid
flowchart LR
    A[3GPP Word files] --> B[Split by clause] --> C[(Qdrant)]
    Q[Question] --> W[Add spec terms] --> S[Hybrid search] --> G[Groq writes answer] --> K{Citation check} --> R[Answer and sources]
    C --> S
```

1. **Split:** each of the 12,888 passages belongs to exactly one clause, so every citation is precise.
2. **Search:** a fixed word list adds spec terms ("phone" adds "UE"). Qdrant then merges a search by meaning
   (`bge-small-en-v1.5`) with a keyword search (BM25). At most two of the eight passages come from one clause.
3. **Answer:** `gpt-oss-120b` on Groq may use only those passages, or say they don't cover the question.
4. **Check:** code rejects an answer if a line has no citation or cites a passage that doesn't exist. It also
   warns about timers and clause numbers that don't appear in the cited text.

It covers Release 18 of TS 23.501, 23.502, 24.501, 38.213, 38.300, 38.304, 38.321 and 38.331.

## Results

Measured on 26 December 2026. These are small tests, so treat gaps of a few questions as noise.

### Does search find the right clause?

60 questions in plain language, labelled with the clauses that answer them.

| Method | Right clause first | Right clause in top 8 | Seconds per question |
|---|---:|---:|---:|
| Keywords | 24 | 40 | 0.09 |
| Meaning | 31 | 52 | 0.05 |
| Hybrid | 32 | 49 | 0.05 |
| Hybrid + reranking | 33 | 52 | 2.25 |
| **Hybrid + word list (used)** | **36** | **53** | **0.05** |

The word list was written after seeing which questions failed, so its result is probably a little flattering.

Two things didn't work out:

- **Rewriting questions with a small model.** It invented a wrong timer name, and searching by meaning with
  the rewritten question alone found 21 of 40 clauses in the top 6, against 33 for the original.
- **Reranking.** It took about 2 seconds per question on a laptop for no clear gain.

### Does it know when to refuse?

It answered all 10 covered questions tested. It refused 9 of 10 questions meant to be out of scope; the tenth,
about 4G location updates, turned out to be covered by TS 23.502. Reading the 10 covered answers by hand found
one that was wrong: how to request system information that isn't being broadcast, where search had missed the
right clause.

### Do the specs improve benchmark accuracy?

**Not on this test.** On 35 random 5G questions from [TeleQnA](https://github.com/netop-team/TeleQnA), the same
model got 26 right from memory and 24 with the specs. The specs fixed 2 answers and broke 4. Those 4 were about
topics outside the eight loaded specs, such as service requirements and network analytics, so the passages only
distracted the model.

What the specs add here is answers you can check, not a higher multiple-choice score. The app itself refuses
when the passages don't cover a question; this test made the model choose an option every time.

## Limits

- Eight specs only. Figures and ASN.1 message definitions are left out.
- The citation check proves that a source exists, not that the answer reads it correctly. Check the clause
  before relying on an answer.
- The free Groq plan behind the demo allows about 100 answers a day per model.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/) and a [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/Prkm24/5g-specs-assistant
cd 5g-specs-assistant
uv sync
cp .env.example .env                       # then add your Groq key
uv run python scripts/download_specs.py    # gets the specs from 3gpp.org
uv run python scripts/build_index.py       # about 30 minutes on a laptop, only once
uv run streamlit run app.py
```

The index is stored on your machine unless you set `QDRANT_URL`.

```bash
uv run pytest                                   # needs no keys
uv run python eval/run_search_eval.py
uv run python eval/run_answer_eval.py refusal
uv run python scripts/download_teleqna.py && uv run python eval/run_answer_eval.py teleqna
```

The 3GPP documents aren't included here because 3GPP holds the copyright. This project isn't affiliated with
3GPP.
