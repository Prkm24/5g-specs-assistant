"""The search index: embeddings, Qdrant storage and hybrid retrieval."""

import os
import uuid
from collections import Counter
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from fastembed import SparseTextEmbedding, TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
from qdrant_client import QdrantClient, models

from specs_assistant.parse import Chunk
from specs_assistant.wording import add_spec_terms

ROOT = Path(__file__).resolve().parent.parent
COLLECTION = "specs_r18"
DENSE_MODEL = "BAAI/bge-small-en-v1.5"
SPARSE_MODEL = "Qdrant/bm25"
RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
MAX_PER_CLAUSE = 2  # so one long clause can't fill every slot
MODES = ("keyword", "meaning", "hybrid", "hybrid+rerank")


@dataclass(frozen=True)
class Passage:
    chunk: Chunk
    score: float


@lru_cache
def dense_model():
    return TextEmbedding(DENSE_MODEL)


@lru_cache
def sparse_model():
    return SparseTextEmbedding(SPARSE_MODEL)


@lru_cache
def rerank_model():
    return TextCrossEncoder(RERANK_MODEL)


def connect():
    """Use Qdrant Cloud if QDRANT_URL is set, otherwise a folder on this machine."""
    load_dotenv(ROOT / ".env")
    url = os.getenv("QDRANT_URL")
    if url:
        return QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY"), timeout=60)
    return QdrantClient(path=str(ROOT / "data" / "qdrant"))


def create_collection(client):
    client.create_collection(
        COLLECTION,
        vectors_config={"dense": models.VectorParams(size=384, distance=models.Distance.COSINE)},
        sparse_vectors_config={"keywords": models.SparseVectorParams(modifier=models.Modifier.IDF)},
    )


def point_id(chunk):
    key = f"{chunk.spec}|{chunk.version}|{chunk.clause}|{chunk.title}|{chunk.path}|{chunk.part}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def to_point(chunk, dense, sparse):
    return models.PointStruct(
        id=point_id(chunk),
        vector={
            "dense": dense.tolist(),
            "keywords": models.SparseVector(**sparse.as_object()),
        },
        payload=asdict(chunk),
    )


def limit_per_clause(passages, most=MAX_PER_CLAUSE):
    seen, kept = Counter(), []
    for passage in passages:
        key = (passage.chunk.spec, passage.chunk.clause)
        seen[key] += 1
        if seen[key] <= most:
            kept.append(passage)
    return kept


def search(client, question, limit=8, mode="hybrid", candidates=30, spec_terms=True):
    """Return the `limit` best passages for a question."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if spec_terms:
        question = add_spec_terms(question)
    dense = sparse = None
    if mode != "keyword":
        dense = next(iter(dense_model().query_embed(question))).tolist()
    if mode != "meaning":
        vector = next(iter(sparse_model().query_embed(question)))
        sparse = models.SparseVector(**vector.as_object())

    if mode == "keyword":
        query = {"query": sparse, "using": "keywords"}
    elif mode == "meaning":
        query = {"query": dense, "using": "dense"}
    else:  # merge both rankings; a passage high in either list rises
        query = {
            "prefetch": [
                models.Prefetch(query=dense, using="dense", limit=candidates),
                models.Prefetch(query=sparse, using="keywords", limit=candidates),
            ],
            "query": models.FusionQuery(fusion=models.Fusion.RRF),
        }
    points = client.query_points(COLLECTION, limit=candidates, with_payload=True, **query).points
    passages = [Passage(Chunk(**p.payload), p.score) for p in points]

    if mode == "hybrid+rerank" and passages:
        scores = rerank_model().rerank(question, [p.chunk.search_text for p in passages])
        passages = [Passage(p.chunk, s) for p, s in zip(passages, scores, strict=True)]
        passages.sort(key=lambda p: p.score, reverse=True)
    return limit_per_clause(passages)[:limit]
