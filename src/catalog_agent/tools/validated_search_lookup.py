"""Lookup tool for previously validated searches."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext
    from catalog_agent.index.vector_store import VectorStore
    from catalog_agent.embedder.base import BaseEmbedder

logger = logging.getLogger(__name__)


class ValidatedSearchLookup(BaseTool):
    """Look up previously validated searches by semantic similarity."""

    def __init__(self, vector_store: VectorStore, embedder: BaseEmbedder) -> None:
        self.vector_store = vector_store
        self.embedder = embedder

    @property
    def name(self) -> str:
        return "validated_search_lookup"

    def get_schema(self) -> dict:
        return {
            "name": "validated_search_lookup",
            "description": (
                "Look up previously validated searches. "
                "Finds queries similar to the current one that were validated "
                "by data producers or consumers. Returns the recommended table "
                "and validation details."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to find similar validated searches",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of similar validated searches (default: 3, max: 10)",
                        "default": 3,
                    },
                },
                "required": ["query"],
            },
        }

    def execute(
        self, context: AgentContext, query: str, top_k: int = 3,
    ) -> tuple[str, dict]:
        top_k = min(top_k, 10)

        try:
            query_embedding = self.embedder.embed(query)
        except Exception as e:
            return f"Error generating embedding: {e}", {"error": str(e)}

        results = self.vector_store.search_validated(query_embedding, top_k=top_k)

        if not results:
            return (
                f"No validated searches found similar to: {query}",
                {"searches_found": 0},
            )

        parts = []
        for r in results:
            p = r["payload"]
            status = p.get("validation_status", "unknown")
            stale = "STALE" if p.get("is_stale") else "Current"
            parts.append(
                f"Query: '{p.get('search_query', 'N/A')}'\n"
                f"Recommended table: {p.get('recommended_table_id', 'N/A')}\n"
                f"Status: {status} | {stale}\n"
                f"Validated by: {p.get('validated_by', 'N/A')} "
                f"({p.get('validator_name', 'N/A')})\n"
                f"Validations: {p.get('validation_count', 0)} | "
                f"Rejections: {p.get('rejection_count', 0)}\n"
                f"Similarity: {r['score']:.3f}\n"
                f"Notes: {p.get('notes', 'None')}"
            )

        result = "\n\n".join(parts)
        context.log_retrieval(
            tool_name="validated_search_lookup",
            tool_input={"query": query, "top_k": top_k},
            result_summary=f"Found {len(results)} validated searches",
        )

        return result, {"searches_found": len(results), "results": results}
