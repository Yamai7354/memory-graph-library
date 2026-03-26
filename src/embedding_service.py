from __future__ import annotations

import hashlib
import math
import re
from typing import List, Protocol


EMBEDDING_DIMENSION = 128


class EmbeddingProvider(Protocol):
    def embed_text(self, text: str) -> List[float]:
        ...

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        ...


class HashEmbeddingProvider:
    """
    Deterministic local placeholder embeddings.

    This is not a semantic model.
    It exists so the storage, indexing, and retrieval interfaces are ready
    before a real embedding provider is plugged in.
    """

    def __init__(self, dimension: int = EMBEDDING_DIMENSION) -> None:
        self.dimension = dimension

    def embed_text(self, text: str) -> List[float]:
        tokens = re.findall(r"[a-zA-Z0-9_]+", text.lower())
        vec = [0.0] * self.dimension

        if not tokens:
            return vec

        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=16).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            magnitude = 0.5 + (digest[5] / 255.0)
            vec[idx] += sign * magnitude

        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        return [self.embed_text(text) for text in texts]


embedding_provider = HashEmbeddingProvider()
