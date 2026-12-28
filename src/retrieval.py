"""Azure embeddings plus lightweight cosine retrieval."""

from __future__ import annotations

import os

import numpy as np
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

API_VERSION = "2024-12-01-preview"


def get_client() -> AzureOpenAI:
    return AzureOpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        azure_endpoint=os.getenv("OPENAI_BASE_URL"),
        api_version=API_VERSION,
    )


def embed_texts(texts: list[str]) -> np.ndarray:
    client = get_client()
    response = client.embeddings.create(
        model=os.getenv("OPENAI_EMBEDDING_DEPLOYMENT"),
        input=texts,
    )
    vectors = [item.embedding for item in response.data]
    return np.array(vectors, dtype=np.float32)


def build_index(chunks: list[dict]) -> dict:
    texts = [chunk["text"] for chunk in chunks]
    if not texts:
        return {"chunks": [], "vectors": np.empty((0, 0), dtype=np.float32)}
    vectors = embed_texts(texts)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors / np.maximum(norms, 1e-12)
    return {"chunks": chunks, "vectors": vectors}


def retrieve(index: dict, query: str, k: int = 5) -> list[dict]:
    if not index.get("chunks"):
        return []
    query_vector = embed_texts([query])[0]
    query_vector = query_vector / max(float(np.linalg.norm(query_vector)), 1e-12)
    raw_scores = index["vectors"] @ query_vector
    weights = np.array(
        [
            chunk.get("metadata", {}).get("source_weight", 1.0)
            for chunk in index["chunks"]
        ],
        dtype=np.float32,
    )
    weighted_scores = raw_scores * weights
    order = np.argsort(-weighted_scores)[:k]
    results: list[dict] = []
    for out_rank, idx in enumerate(order, start=1):
        chunk = dict(index["chunks"][int(idx)])
        chunk["rank"] = out_rank
        chunk["score"] = float(raw_scores[int(idx)])
        chunk["weighted_score"] = float(weighted_scores[int(idx)])
        results.append(chunk)
    return results
