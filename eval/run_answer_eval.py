"""Test answers on TeleQnA questions and on questions the specs don't cover.

  uv run python eval/run_answer_eval.py teleqna   same model with and without the specs
  uv run python eval/run_answer_eval.py refusal   does it answer only what is covered?

Results are saved after every call, so a run stopped by Groq's daily limit carries on
where it left off. The sample is fixed by a seed and rules chosen before the first run.
"""

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

from groq import RateLimitError
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]

from search_questions import QUESTIONS  # noqa: E402

from specs_assistant import answer, store  # noqa: E402

SAVED = ROOT / "data" / "answer_eval.json"  # not committed: contains TeleQnA questions
SUMMARY = ROOT / "eval" / "answer_results.json"
SAMPLE_SIZE = 35
SEED = 5
# 5G radio and core terms. TeleQnA also has LTE, charging, IMS and Wi-Fi questions.
ABOUT_5G = re.compile(
    r"\b(5G\w*|NR|gNB|NG-RAN|AMF|SMF|UPF|RRC\w*|PDU [Ss]ession|S-NSSAI|NSSAI|5QI|DRX|BWP)\b"
)
OUT_OF_SCOPE = [
    "What is the maximum output power of a power class 3 phone in band n78?",
    "How does Wi-Fi 7 multi-link operation work?",
    "Which Diameter command does the MME send to the HSS to update a location in 4G?",  # in fact covered by TS 23.502
    "What fields are in a 5G charging data record sent to the CHF?",
    "How does the O-RAN near-real-time RIC talk to the base station over E2?",
    "What are the steps of a TLS 1.3 handshake?",
    "How much did operators pay in India's 2022 5G spectrum auction?",
    "What compression methods does eCPRI fronthaul support?",
    "What SIP response code means that the callee is busy?",
    "Which antenna gain should I choose for a rural 700 MHz site?",
]


class Choice(BaseModel):
    option: int


CHOICE_SCHEMA = {
    "type": "object",
    "properties": {"option": {"type": "integer"}},
    "required": ["option"],
    "additionalProperties": False,
}


def load_saved():
    return json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}


def save(saved):
    SAVED.write_text(json.dumps(saved, indent=1, ensure_ascii=False), encoding="utf-8")


def teleqna_sample():
    questions = json.loads((ROOT / "data" / "teleqna.json").read_text(encoding="utf-8"))
    eligible = [
        (key, q)
        for key, q in sorted(questions.items())
        if q["category"] == "Standards specifications"
        and "[3GPP Release" in q["question"]
        and ABOUT_5G.search(q["question"])
    ]
    return random.Random(SEED).sample(eligible, SAMPLE_SIZE), len(eligible)


def choose(groq, question, options, passages):
    """Both conditions get the same prompt, except for the passages."""
    system = "Answer the multiple-choice telecom question. Reply with the number of the best option."
    content = {"question": question, "options": options}
    if passages:
        system += " Use the 3GPP passages where they help; otherwise use your own knowledge."
        content["passages"] = answer.format_passages(passages)
    response = groq.chat.completions.create(
        model=answer.MODEL,
        temperature=0,
        reasoning_effort="low",
        max_completion_tokens=1000,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(content, ensure_ascii=False)},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "choice", "strict": True, "schema": CHOICE_SCHEMA},
        },
    )
    return Choice.model_validate_json(response.choices[0].message.content).option


def run_teleqna(qdrant, groq, saved):
    sample, eligible = teleqna_sample()
    for number, (key, q) in enumerate(sample, 1):
        question = re.sub(r"\s*\[3GPP Release \d+\]", "", q["question"])
        options = {name: text for name, text in q.items() if name.startswith("option ")}
        correct = int(re.match(r"option (\d+)", q["answer"])[1])
        for condition in ("without_specs", "with_specs"):
            slot = f"{condition}|{key}"
            if slot in saved:
                continue
            passages = []
            if condition == "with_specs":
                passages = store.search(qdrant, question, answer.PASSAGES, answer.SEARCH_MODE)
            picked = choose(groq, question, options, passages)
            saved[slot] = {"picked": picked, "correct": correct}
            save(saved)
        print(f"{number}/{len(sample)}", flush=True)
    right = {
        c: [saved[f"{c}|{key}"]["picked"] == saved[f"{c}|{key}"]["correct"] for key, _ in sample]
        for c in ("without_specs", "with_specs")
    }
    pairs = list(zip(right["without_specs"], right["with_specs"], strict=True))
    return {
        "model": answer.MODEL,
        "questions": len(sample),
        "eligible_questions": eligible,
        "right_without_specs": sum(right["without_specs"]),
        "right_with_specs": sum(right["with_specs"]),
        "fixed_by_specs": sum(not a and b for a, b in pairs),
        "broken_by_specs": sum(a and not b for a, b in pairs),
    }


def run_refusal(qdrant, groq, saved):
    covered = [q for q, _ in random.Random(SEED).sample(QUESTIONS, 10)]
    for expected, questions in ((True, covered), (False, OUT_OF_SCOPE)):
        for question in questions:
            slot = f"refusal|{question}"
            if slot in saved:
                continue
            started = time.perf_counter()
            try:
                result = answer.answer_question(qdrant, groq, question, (answer.MODEL,))
                saved[slot] = {
                    "answered": result.covered,
                    "text": result.text,
                    "unverified": result.unverified,
                    "sources": [
                        f"{p.chunk.spec} {p.chunk.clause}"
                        for n, p in enumerate(result.passages, 1)
                        if n in result.cited
                    ],
                    "seconds": round(time.perf_counter() - started, 1),
                }
            except answer.AnswerError as error:
                saved[slot] = {"answered": None, "text": f"ERROR {error}", "unverified": []}
            save(saved)
            print("expected", expected, "got", saved[slot]["answered"], "|", question, flush=True)
    rows = {q: saved[f"refusal|{q}"] for q in covered + OUT_OF_SCOPE}
    return {
        "model": answer.MODEL,
        "covered_questions": len(covered),
        "covered_answered": sum(rows[q]["answered"] is True for q in covered),
        "uncovered_questions": len(OUT_OF_SCOPE),
        "uncovered_refused": sum(rows[q]["answered"] is False for q in OUT_OF_SCOPE),
        "answers_with_unverified_terms": sum(bool(r["unverified"]) for r in rows.values()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("test", choices=["teleqna", "refusal"])
    test = parser.parse_args().test
    qdrant, groq, saved = store.connect(), answer.create_client(max_retries=8), load_saved()
    try:
        result = (run_teleqna if test == "teleqna" else run_refusal)(qdrant, groq, saved)
    except RateLimitError as error:
        sys.exit(f"Groq limit reached. Progress is saved; run this again later. {error}")
    finally:
        qdrant.close()
    summary = json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else {}
    summary[test] = result
    SUMMARY.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
