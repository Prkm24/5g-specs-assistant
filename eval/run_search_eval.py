"""How often does each search method find a right clause? Needs no Groq calls."""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]

from heldout_questions import HELDOUT  # noqa: E402
from search_questions import QUESTIONS, matches  # noqa: E402

from specs_assistant import store  # noqa: E402

METHODS = [(mode, False) for mode in store.MODES] + [("hybrid", True)]
ALL = QUESTIONS + HELDOUT


def main():
    client = store.connect()
    report = {}
    for mode, spec_terms in METHODS:
        store.search(client, "warm up", mode=mode)  # leave model loading out of the timing
        ranks, started = [], time.perf_counter()
        for question, labels in ALL:
            found = store.search(client, question, mode=mode, spec_terms=spec_terms)
            hits = [i for i, p in enumerate(found, 1) if matches(p.chunk.spec, p.chunk.clause, labels)]
            ranks.append(hits[0] if hits else None)
        seconds = time.perf_counter() - started
        name = mode + (" + word list (used by the app)" if spec_terms else "")
        report[name] = {
            "questions": len(ranks),
            "right_clause_first": sum(r == 1 for r in ranks),
            "right_clause_in_top_8": sum(r is not None for r in ranks),
            "of_first_40": sum(r is not None for r in ranks[: len(QUESTIONS)]),
            "of_later_20": sum(r is not None for r in ranks[len(QUESTIONS) :]),
            "seconds_per_question": round(seconds / len(ranks), 2),
        }
        print(name, report[name], flush=True)
    client.close()
    print("\nMissed by the app:", *[q for (q, _), r in zip(ALL, ranks, strict=True) if r is None], sep="\n- ")
    (ROOT / "eval" / "search_results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
