from __future__ import annotations

import hashlib
import math
import re


TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9+\-.]{1,}")


class MockEmbedder:
    """Deterministic hashing embedder good enough for MVP similarity tests."""

    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in TOKEN_RE.findall((text or "").lower()):
            index = int(hashlib.sha1(token.encode("utf-8")).hexdigest(), 16) % self.dimensions
            vector[index] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        if not norm:
            return vector
        return [value / norm for value in vector]


def cosine_similarity(left: list[float] | None, right: list[float] | None) -> float:
    if not left or not right:
        return 0.0
    size = min(len(left), len(right))
    if not size:
        return 0.0
    return sum(left[i] * right[i] for i in range(size))


def average_embeddings(vectors: list[list[float]]) -> list[float]:
    vectors = [vector for vector in vectors if vector]
    if not vectors:
        return []
    size = max(len(vector) for vector in vectors)
    averaged = [0.0] * size
    for vector in vectors:
        for index, value in enumerate(vector):
            averaged[index] += value
    averaged = [value / len(vectors) for value in averaged]
    norm = math.sqrt(sum(value * value for value in averaged))
    return [value / norm for value in averaged] if norm else averaged
