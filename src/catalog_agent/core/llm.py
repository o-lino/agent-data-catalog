"""Google Gemini LLM client with multi-key rotation, tool calling, cost tracking, and retry."""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

COST_PER_MILLION_INPUT_TOKENS = 0.25
COST_PER_MILLION_OUTPUT_TOKENS = 0.25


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


class GeminiClient:
    """Client for Google Gemini LLM with automatic API key rotation.

    Rotates keys on rate limit errors (429) to maximize throughput.

    Args:
        api_key: Primary Google AI API key.
        model: Model name to use for completions.
        temperature: Sampling temperature.
        max_token_budget: Maximum token budget for a conversation.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.1-flash-lite-preview",
        temperature: float = 0.0,
        max_token_budget: int = 128000,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.max_token_budget = max_token_budget
        self._api_keys = get_api_keys()
        self._current_key_idx = 0
        self._clients = [genai.Client(api_key=k) for k in self._api_keys]
        self._total_tokens_used = 0
        self._total_cost = 0.0
        self._total_retries = 0
        self._key_rotations = 0

    def _get_client(self) -> genai.Client:
        # Automatic rotation on every call to balance load across all keys
        client = self._clients[self._current_key_idx]
        self._current_key_idx = (self._current_key_idx + 1) % len(self._api_keys)
        return client

    def _rotate_key(self) -> None:
        # Key rotation is now proactive in _get_client, 
        # but we keep this for 429 retries
        self._total_retries += 1
        self._key_rotations += 1
        logger.debug("LLM retry rotation triggered.")

    @property
    def total_tokens_used(self) -> int:
        return self._total_tokens_used

    @property
    def total_cost(self) -> float:
        return self._total_cost

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        input_cost = (input_tokens / 1_000_000) * COST_PER_MILLION_INPUT_TOKENS
        output_cost = (output_tokens / 1_000_000) * COST_PER_MILLION_OUTPUT_TOKENS
        return input_cost + output_cost

    def _track_usage(self, usage: types.GenerateContentResponseUsageMetadata) -> None:
        input_tokens = usage.prompt_token_count or 0
        output_tokens = usage.candidates_token_count or 0
        total = input_tokens + output_tokens
        self._total_tokens_used += total
        self._total_cost += self._calculate_cost(input_tokens, output_tokens)
        logger.debug(
            "Token usage: input=%d, output=%d, total=%d, cumulative=%d",
            input_tokens, output_tokens, total, self._total_tokens_used,
        )

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[types.Tool] | None = None,
        system_instruction: str | None = None,
    ) -> types.GenerateContentResponse:
        if self._total_tokens_used >= self.max_token_budget:
            raise RuntimeError(
                f"Token budget exceeded: {self._total_tokens_used} >= {self.max_token_budget}"
            )

        content_parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            content_parts.append(
                types.Content(role=role, parts=[types.Part.from_text(text=content)])
            )

        config = types.GenerateContentConfig(
            temperature=self.temperature,
            tools=tools,
            system_instruction=system_instruction,
        )

        for attempt in range(5):
            try:
                response = self._get_client().models.generate_content(
                    model=self.model,
                    contents=content_parts,
                    config=config,
                )
                if response.usage_metadata:
                    self._track_usage(response.usage_metadata)
                return response
            except Exception as e:
                error_str = str(e).lower()
                if "429" in error_str or "rate" in error_str or "quota" in error_str:
                    self._rotate_key()
                    self._total_retries += 1
                    wait = min(2 ** attempt * 3, 30)
                    logger.warning(
                        "LLM rate limited (attempt %d), waiting %ds...",
                        attempt + 1, wait,
                    )
                    time.sleep(wait)
                else:
                    logger.error("Gemini API call failed: %s", e)
                    raise

        raise RuntimeError("LLM failed after 5 attempts with all keys")

    def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        response = self.chat(
            messages=[{"role": "user", "content": prompt}],
            system_instruction=system_instruction,
        )
        return response.text or ""

    def generate_table_description(
        self,
        table_name: str,
        columns: list[str],
        column_types: list[str],
        database: str,
    ) -> str:
        col_info = ", ".join(
            f"{name} ({dtype})" for name, dtype in zip(columns, column_types)
        )
        prompt = (
            f"Generate a concise business description for the database table "
            f"'{table_name}' in database '{database}'. "
            f"Columns: {col_info}. "
            f"Return only the description in one sentence, in Portuguese."
        )
        return self.generate_text(prompt)

    def infer_column_description(
        self,
        column_name: str,
        data_type: str,
        table_context: str,
    ) -> str:
        prompt = (
            f"Infer a description for the column '{column_name}' (type: {data_type}) "
            f"in table '{table_context}'. Return only the description in one short "
            f"sentence, in Portuguese."
        )
        return self.generate_text(prompt)

    def check_budget_remaining(self) -> float:
        if self.max_token_budget == 0:
            return 0.0
        remaining = max(0, self.max_token_budget - self._total_tokens_used)
        return (remaining / self.max_token_budget) * 100.0

    @property
    def stats(self) -> dict:
        return {
            "total_tokens": self._total_tokens_used,
            "total_cost": round(self._total_cost, 6),
            "total_retries": self._total_retries,
            "key_rotations": self._key_rotations,
            "keys_available": len(self._api_keys),
        }
