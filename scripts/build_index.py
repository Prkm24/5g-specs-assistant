"""Split the downloaded specs, embed them and load them into Qdrant.

Embeddings are saved in data/embeddings, so an interrupted run carries on where it
stopped, and loading the same specs into another Qdrant server takes minutes.
Use --embed-only to stop before touching Qdrant.
"""

import argparse
import hashlib
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from specs_assistant import store  # noqa: E402
from specs_assistant.parse import parse_folder  # noqa: E402

CACHE = ROOT / "data" / "embeddings"
GROUP = 256


def embed(chunks):
    """Return one dense vector per chunk, reusing saved ones."""
    CACHE.mkdir(parents=True, exist_ok=True)
    # Similar lengths together means less padding, which is much faster on a CPU.
    order = sorted(range(len(chunks)), key=lambda i: len(chunks[i].search_text))
    vectors = np.zeros((len(chunks), 384), dtype=np.float32)
    started, fresh = time.time(), 0
    for start in range(0, len(order), GROUP):
        group = order[start : start + GROUP]
        texts = [chunks[i].search_text for i in group]
        name = hashlib.sha256("\0".join([store.DENSE_MODEL, *texts]).encode()).hexdigest()[:24]
        saved = CACHE / f"{name}.npy"
        if saved.exists():
            result = np.load(saved)
        else:
            result = np.array(list(store.dense_model().embed(texts, batch_size=16)), dtype=np.float32)
            np.save(saved, result)
            fresh += len(group)
        vectors[group] = result
        done = start + len(group)
        print(f"embedded {done}/{len(chunks)} ({fresh} new, {time.time() - started:.0f}s)", flush=True)
    return vectors


def load(client, chunks, vectors):
    if client.collection_exists(store.COLLECTION):
        client.delete_collection(store.COLLECTION)  # rebuild, so no stale clauses stay behind
    store.create_collection(client)
    for start in range(0, len(chunks), GROUP):
        group = chunks[start : start + GROUP]
        sparse = store.sparse_model().embed([c.search_text for c in group])
        points = [
            store.to_point(c, v, s)
            for c, v, s in zip(group, vectors[start : start + GROUP], sparse, strict=True)
        ]
        client.upsert(store.COLLECTION, points)
        print(f"loaded {start + len(group)}/{len(chunks)}", flush=True)
    stored = client.count(store.COLLECTION).count
    if stored != len(chunks):
        raise RuntimeError(f"Expected {len(chunks)} chunks in Qdrant, found {stored}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--embed-only", action="store_true")
    args = parser.parse_args()

    folders = sorted((ROOT / "data" / "raw").glob("*_v*"))
    if not folders:
        sys.exit("No specs found. Run scripts/download_specs.py first.")
    chunks = [chunk for folder in folders for chunk in parse_folder(folder)]
    print(f"{len(chunks)} chunks from {len(folders)} specs", flush=True)
    vectors = embed(chunks)
    if not args.embed_only:
        client = store.connect()
        load(client, chunks, vectors)
        client.close()
        print("Index ready")


if __name__ == "__main__":
    main()
