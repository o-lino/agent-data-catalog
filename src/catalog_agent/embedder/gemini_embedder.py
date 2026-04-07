"""Gemini embedding model with multi-key rotation for rate limits.

Uses gemini-embedding-001 (768 dims, 100 batch size, higher rate limits).
"""

from __future__ import annotations

import logging
import os
import time

from google import genai

from catalog_agent.embedder.base import BaseEmbedder

logger = logging.getLogger(__name__)


def get_api_keys() -> list[str]:
    """Get all available API keys from environment."""
    keys = []
    key = os.getenv("GEMINI_API_KEY", "")
    if key:
        keys.append(key)
    for i in range(2, 10):
        key = os.getenv(f"GEMINI_API_KEY_{i}", "")
        if key:
            keys.append(key)
    return keys if keys else [""]


class GeminiEmbedder(BaseEmbedder):
    """Gemini Embedding 001 with automatic API key rotation.

    gemini-embedding-001: 768 dims, batch up to 100, higher RPM limits.

    Args:
        api_key: Primary Google AI API key.
        model: Model name for embeddings.
        dimensions: Output embedding dimensions.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-embedding-001",
        dimensions: int = 768,
    ) -> None:
        self.model = model
        self._dimensions = dimensions
        self._api_keys = get_api_keys()
        self._current_key_idx = 0
        self._clients = [genai.Client(api_key=k) for k in self._api_keys]
        self._total_embeddings = 0
        self._total_retries = 0
        self._key_rotations = 0
        logger.info("Initialized GeminiEmbedder: model=%s, dims=%d, keys=%d",
                    model, dimensions, len(self._api_keys))

    def _get_client(self) -> genai.Client:
        return self._clients[self._current_key_idx]

    def _rotate_key(self) -> None:
        if len(self._api_keys) > 1:
            self._current_key_idx = (self._current_key_idx + 1) % len(self._api_keys)
            self._key_rotations += 1
            logger.debug("Rotated to API key %d/%d",
                        self._current_key_idx + 1, len(self._api_keys))

    def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        for attempt in range(5):
            try:
                result = self._get_client().models.embed_content(
                    model=self.model,
                    contents=text,
                )
                self._total_embeddings += 1
                return result.embeddings[0].values
            except Exception as e:
                error_str = str(e).lower()
                if "429" in error_str or "rate" in error_str or "quota" in error_str:
                    self._rotate_key()
                    self._total_retries += 1
                    wait = min(2 ** attempt * 2, 30)
                    logger.warning("Rate limited (attempt %d), waiting %ds...",
                                  attempt + 1, wait)
                    time.sleep(wait)
                else:
                    logger.error("Embedding error: %s", e)
                    raise
        raise RuntimeError("Failed to embed after 5 attempts with all keys")

    def embed_batch(
        self, texts: list[str], batch_size: int = 100,
    ) -> list[list[float]]:
        """Generate embeddings for a batch of texts.

        gemini-embedding-001 supports up to 100 per batch.
        """
        all_embeddings: list[list[float]] = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]

            for attempt in range(5):
                try:
                    result = self._get_client().models.embed_content(
                        model=self.model,
                        contents=batch,
                    )
                    batch_embeddings = [emb.values for emb in result.embeddings]
                    all_embeddings.extend(batch_embeddings)
                    self._total_embeddings += len(batch)
                    break
                except Exception as e:
                    error_str = str(e).lower()
                    if "429" in error_str or "rate" in error_str or "quota" in error_str:
                        self._rotate_key()
                        self._total_retries += 1
                        wait = min(2 ** attempt * 3, 30)
                        logger.warning("Rate limited batch %d (attempt %d), waiting %ds...",
                                      i // batch_size + 1, attempt + 1, wait)
                        time.sleep(wait)
                    else:
                        logger.error("Batch embedding error at index %d: %s", i, e)
                        for text in batch:
                            try:
                                all_embeddings.append(self.embed(text))
                            except Exception:
                                all_embeddings.append([0.0] * self._dimensions)
                        break
            else:
                logger.error("Failed to embed batch %d after 5 attempts",
                           i // batch_size + 1)
                all_embeddings.extend([[0.0] * self._dimensions] * len(batch))

            if i + batch_size < len(texts):
                time.sleep(0.05)

        return all_embeddings

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def total_embeddings(self) -> int:
        return self._total_embeddings

    @property
    def stats(self) -> dict:
        return {
            "total_embeddings": self._total_embeddings,
            "total_retries": self._total_retries,
            "key_rotations": self._key_rotations,
            "keys_available": len(self._api_keys),
        }
