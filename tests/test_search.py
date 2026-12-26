from qdrant_client import QdrantClient

from specs_assistant import store
from specs_assistant.parse import Chunk
from specs_assistant.wording import add_spec_terms


def test_word_list_adds_terms_and_keeps_the_question():
    question = "What happens when a phone loses connection during a handover?"
    result = add_spec_terms(question)
    assert result.startswith(question)
    assert "UE" in result and "T304" in result
    assert add_spec_terms("What is a 5QI?") == "What is a 5QI?"


def test_hybrid_search_and_clause_limit():
    chunks = [Chunk("38.331", "1", "5.1", "Paging", "", i, f"Paging message part {i}") for i in range(4)]
    chunks.append(Chunk("38.321", "1", "5.7", "DRX", "", 0, "Discontinuous reception saves power"))
    client = QdrantClient(":memory:")
    store.create_collection(client)
    texts = [c.search_text for c in chunks]
    vectors = zip(chunks, store.dense_model().embed(texts), store.sparse_model().embed(texts), strict=True)
    client.upsert(store.COLLECTION, [store.to_point(*v) for v in vectors])

    found = [p.chunk.clause for p in store.search(client, "paging message", limit=5)]
    assert found == ["5.1", "5.1", "5.7"]
