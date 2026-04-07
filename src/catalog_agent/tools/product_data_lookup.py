"""Lookup tool for product-to-data mappings."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext
    from catalog_agent.index.vector_store import VectorStore
    from catalog_agent.embedder.base import BaseEmbedder

logger = logging.getLogger(__name__)


class ProductDataLookup(BaseTool):
    """Look up product-to-data mappings."""

    def __init__(self, vector_store: VectorStore, embedder: BaseEmbedder) -> None:
        self.vector_store = vector_store
        self.embedder = embedder

    @property
    def name(self) -> str:
        return "product_data_lookup"

    def get_schema(self) -> dict:
        return {
            "name": "product_data_lookup",
            "description": (
                "Look up product-to-data mappings. "
                "Finds which tables are mapped to specific data products. "
                "Use when the user mentions a product name."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {
                        "type": "string",
                        "description": "Name of the data product to look up",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of similar products (default: 3, max: 10)",
                        "default": 3,
                    },
                },
                "required": ["product_name"],
            },
        }

    def execute(
        self, context: AgentContext, product_name: str, top_k: int = 3,
    ) -> tuple[str, dict]:
        top_k = min(top_k, 10)

        try:
            query_embedding = self.embedder.embed(product_name)
        except Exception as e:
            return f"Error generating embedding: {e}", {"error": str(e)}

        results = self.vector_store.search_products(query_embedding, top_k=top_k)

        if not results:
            return (
                f"No product mappings found for: {product_name}",
                {"products_found": 0},
            )

        parts = []
        for r in results:
            p = r["payload"]
            stale = "STALE" if p.get("is_stale") else "Current"
            parts.append(
                f"Product: {p.get('product_name', 'N/A')} "
                f"(Domain: {p.get('product_domain', 'N/A')})\n"
                f"Description: {p.get('product_description', 'N/A')[:200]}\n"
                f"Best table: {p.get('best_table_id', 'N/A')} "
                f"(Priority: {p.get('table_priority', 'N/A')})\n"
                f"Reason: {p.get('best_table_reason', 'N/A')[:200]}\n"
                f"Status: {p.get('validation_status', 'N/A')} | {stale}\n"
                f"Validated by: {p.get('validated_by', 'N/A')}\n"
                f"Similarity: {r['score']:.3f}"
            )

        result = "\n\n".join(parts)
        context.log_retrieval(
            tool_name="product_data_lookup",
            tool_input={"product_name": product_name, "top_k": top_k},
            result_summary=f"Found {len(results)} product mappings",
        )

        return result, {"products_found": len(results), "results": results}
