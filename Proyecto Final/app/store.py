from __future__ import annotations

from pathlib import Path
from typing import Any
import chromadb

from app.chunk import Chunk

CHROMA_DIR = Path(__file__).resolve().parent.parent / "chroma"
COLLECTION_NAME = "rag_documents"


def get_collection():
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_chunks(chunks: list[Chunk], embeddings: list[list[float]]) -> int:
    if not chunks:
        return 0
    collection = get_collection()
    collection.upsert(
        ids=[c.id for c in chunks],
        documents=[c.text for c in chunks],
        embeddings=embeddings,
        metadatas=[
            {
                "source": c.source,
                "title": c.title,
                "chunk_index": c.chunk_index,
            }
            for c in chunks
        ],
    )
    return len(chunks)


def query_similar(query_embedding: list[float], top_k: int = 3) -> list[dict[str, Any]]:
    collection = get_collection()
    total = collection.count()
    if total == 0:
        return []

    n_results = min(top_k, total)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )

    hits: list[dict[str, Any]] = []
    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0]

    for rank, (doc, meta, dist) in enumerate(zip(docs, metas, dists), start=1):
        cosine_score = round(max(0.0, 1.0 - float(dist)), 4)
        hits.append(
            {
                "rank": rank,
                "source": meta.get("source", "desconocido"),
                "title": meta.get("title", ""),
                "chunk_index": meta.get("chunk_index", 0),
                "text": doc,
                "score": cosine_score,
            }
        )
    return hits


def store_stats() -> dict[str, Any]:
    collection = get_collection()
    total = collection.count()
    return {
        "collection": COLLECTION_NAME,
        "indexed_chunks": total,
        "total_chunks": total,
        "persist_directory": str(CHROMA_DIR),
    }