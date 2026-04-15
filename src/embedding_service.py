from __future__ import annotations

import hashlib
import math
import os
import re
from typing import Any, Dict
from typing import List, Protocol

import httpx

EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "128"))


class EmbeddingProvider(Protocol):
    @property
    def dimension(self) -> int:
        ...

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


class OpenAICompatibleEmbeddingProvider:
    """
    OpenAI-compatible embeddings client (works with LM Studio / compatible APIs).
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        timeout_s: float = 20.0,
        dimension_hint: int = EMBEDDING_DIMENSION,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._api_key = api_key
        self._timeout_s = timeout_s
        self._dimension = dimension_hint

    @property
    def dimension(self) -> int:
        return self._dimension

    def _candidate_urls(self) -> List[str]:
        # Accept either BASE=/v1 or BASE=/
        if self._base_url.endswith("/v1"):
            return [f"{self._base_url}/embeddings"]
        return [f"{self._base_url}/v1/embeddings", f"{self._base_url}/embeddings"]

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _post_embeddings(self, input_data: Any) -> List[List[float]]:
        payload = {"model": self._model, "input": input_data}
        last_error: Exception | None = None
        with httpx.Client(timeout=self._timeout_s) as client:
            for url in self._candidate_urls():
                try:
                    r = client.post(url, json=payload, headers=self._headers())
                    r.raise_for_status()
                    data = r.json()
                    items = data.get("data") or []
                    vectors: List[List[float]] = []
                    for item in items:
                        emb = item.get("embedding")
                        if isinstance(emb, list) and emb:
                            vectors.append([float(x) for x in emb])
                    if vectors:
                        # Keep dimension synced with provider response.
                        self._dimension = len(vectors[0])
                        return vectors
                except Exception as exc:
                    last_error = exc
                    continue
        raise RuntimeError(f"embedding request failed: {last_error}")

    def embed_text(self, text: str) -> List[float]:
        vecs = self._post_embeddings(text)
        return vecs[0] if vecs else [0.0] * self._dimension

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        return self._post_embeddings(texts)


class FallbackEmbeddingProvider:
    """
    Wraps a primary provider and falls back to hash embeddings on failure.
    """

    def __init__(self, primary: EmbeddingProvider, fallback: HashEmbeddingProvider):
        self.primary = primary
        self.fallback = fallback
        self._dimension = getattr(primary, "dimension", fallback.dimension)

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_text(self, text: str) -> List[float]:
        try:
            vec = self.primary.embed_text(text)
            self._dimension = len(vec) if vec else self._dimension
            return vec
        except Exception:
            return self.fallback.embed_text(text)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        try:
            vecs = self.primary.embed_texts(texts)
            if vecs and vecs[0]:
                self._dimension = len(vecs[0])
            return vecs
        except Exception:
            return self.fallback.embed_texts(texts)


def _build_provider() -> EmbeddingProvider:
    provider_name = os.getenv("EMBEDDING_PROVIDER", "hash").strip().lower()
    fallback = HashEmbeddingProvider(dimension=EMBEDDING_DIMENSION)

    if provider_name in {"lmstudio", "openai", "openai_compatible"}:
        base_url = os.getenv("EMBEDDING_BASE_URL", os.getenv("LLM_BASE_URL", "http://127.0.0.1:1234")).strip()
        model = os.getenv("EMBEDDING_MODEL", "text-embedding-nomic-embed-text-v1.5").strip()
        api_key = os.getenv("EMBEDDING_API_KEY", os.getenv("LLM_API_KEY", "")).strip()
        timeout_s = float(os.getenv("EMBEDDING_TIMEOUT_S", "20.0"))
        primary = OpenAICompatibleEmbeddingProvider(
            base_url=base_url,
            model=model,
            api_key=api_key,
            timeout_s=timeout_s,
            dimension_hint=EMBEDDING_DIMENSION,
        )
        return FallbackEmbeddingProvider(primary=primary, fallback=fallback)

    return fallback


embedding_provider = _build_provider()


def get_embedding_dimension() -> int:
    """
    Returns current embedding dimension. If using remote provider, this starts with
    EMBEDDING_DIMENSION and updates after first successful embedding call.
    """
    return getattr(embedding_provider, "dimension", EMBEDDING_DIMENSION)
