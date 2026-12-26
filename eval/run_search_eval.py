"""How often does each search mode find a right clause? Needs no Groq calls."""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]

from search_questions import QUESTIONS, matches  # noqa: E402

from specs_assistant import store  # noqa: E402

client = store.connect()
report = {}
misses = {}
for mode in store.MODES:
    store.search(client, "warm up", mode=mode)  # leave model loading out of the timing
    ranks, started = [], time.perf_counter()
    for question, labels in QUESTIONS:
        found = store.search(client, question, limit=10, mode=mode)
        hits = [i for i, p in enumerate(found, 1) if matches(p.chunk.spec, p.chunk.clause, labels)]
        ranks.append(hits[0] if hits else None)
    n = len(ranks)
    report[mode] = {
        "hit@1": sum(r == 1 for r in ranks),
        "hit@6": sum(r is not None and r <= 6 for r in ranks),
        "hit@10": sum(r is not None for r in ranks),
        "mrr@10": round(sum(1 / r for r in ranks if r) / n, 3),
        "questions": n,
        "ms_per_question": round((time.perf_counter() - started) / n * 1000),
    }
    misses[mode] = [q for (q, _), r in zip(QUESTIONS, ranks, strict=True) if r is None or r > 6]
    print(mode, report[mode], flush=True)
client.close()

(ROOT / "eval" / "search_results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
for mode in store.MODES[2:]:
    print(f"\nNot in the top 6 ({mode}):", *misses[mode], sep="\n- ")
