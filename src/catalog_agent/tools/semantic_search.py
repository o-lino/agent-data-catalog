"""Semantic search tool using embedding similarity."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext
    from catalog_agent.index.vector_store import VectorStore
    from catalog_agent.embedder.base import BaseEmbedder

logger = logging.getLogger(__name__)


class SemanticSearchTool(BaseTool):
    """Search tables by semantic similarity using embeddings."""

    def __init__(self, vector_store: VectorStore, embedder: BaseEmbedder) -> None:
        self.vector_store = vector_store
        self.embedder = embedder

    @property
    def name(self) -> str:
        return "semantic_search"

    def get_schema(self) -> dict:
        return {
            "name": "semantic_search",
            "description": (
                "Search for database tables using semantic similarity. "
                "Matches your query against table descriptions, column descriptions, "
                "and metadata via vector embeddings. Use natural language to describe "
                "what data you need."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language query describing the data you need",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of top results (default: 5, max: 20)",
                        "default": 5,
                    },
                },
                "required": ["query"],
            },
        }

    def execute(
        self, context: AgentContext, query: str, top_k: int = 5,
    ) -> tuple[str, dict]:
        top_k = min(top_k, 20)

        try:
            query_embedding = self.embedder.embed(query)
        except Exception as e:
            return f"Error generating embedding: {e}", {"error": str(e)}

        results = self.vector_store.search_tables(query_embedding, top_k=top_k)

        if not results:
            return f"No tables found for query: {query}", {"tables_found": 0}

        parts = []
        for r in results:
            p = r["payload"]
            parts.append(
                f"Table: {p.get('table_name', 'N/A')} (ID: {r['id']})\n"
                f"Database: {p.get('database', 'N/A')} | "
                f"Type: {p.get('table_type', 'N/A')} | "
                f"Quality: {p.get('quality_pct', 0)}% | "
                f"Domain: {p.get('business_domain', 'N/A')}\n"
                f"Description: {p.get('description', 'N/A')[:200]}\n"
                f"Similarity: {r['score']:.3f}"
            )

        result = "\n\n".join(parts)
        context.log_retrieval(
            tool_name="semantic_search",
            tool_input={"query": query, "top_k": top_k},
            result_summary=f"Found {len(results)} tables",
        )

        return result, {"tables_found": len(results), "results": results}
