"""Filter search tool for structured filtering."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext
    from catalog_agent.index.vector_store import VectorStore

logger = logging.getLogger(__name__)


class FilterSearchTool(BaseTool):
    """Search tables using structured filters."""

    def __init__(self, vector_store: VectorStore) -> None:
        self.vector_store = vector_store

    @property
    def name(self) -> str:
        return "filter_search"

    def get_schema(self) -> dict:
        return {
            "name": "filter_search",
            "description": (
                "Search tables using structured filters. "
                "Filter by table_type (SOR/SOT/SPEC), business_domain, "
                "is_golden_source, min_quality, update_frequency."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "table_type": {
                        "type": "string",
                        "description": "Table type: SOR, SOT, or SPEC",
                        "enum": ["SOR", "SOT", "SPEC"],
                    },
                    "business_domain": {
                        "type": "string",
                        "description": "Business domain filter",
                    },
                    "is_golden_source": {
                        "type": "boolean",
                        "description": "Filter by golden source status",
                    },
                    "min_quality": {
                        "type": "number",
                        "description": "Minimum quality percentage (0-100)",
                    },
                    "update_frequency": {
                        "type": "string",
                        "description": "Update frequency: D-0, D-1, D-2, etc.",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of results (default: 20, max: 50)",
                        "default": 20,
                    },
                },
                "required": [],
            },
        }

    def execute(
        self,
        context: AgentContext,
        top_k: int = 20,
        table_type: str | None = None,
        business_domain: str | None = None,
        is_golden_source: bool | None = None,
        min_quality: float | None = None,
        update_frequency: str | None = None,
    ) -> tuple[str, dict]:
        top_k = min(top_k, 50)

        filters: dict = {}
        if table_type:
            filters["table_type"] = table_type
        if business_domain:
            filters["business_domain"] = business_domain
        if is_golden_source is not None:
            filters["is_golden_source"] = is_golden_source
        if min_quality is not None:
            filters["min_quality"] = min_quality

        dummy_vector = [0.0] * 3072
        results = self.vector_store.search_tables(
            dummy_vector, top_k=top_k, filters=filters,
        )

        if not results:
            filter_desc = ", ".join(f"{k}={v}" for k, v in filters.items())
            return f"No tables found for filters: {filter_desc}", {"tables_found": 0}

        parts = []
        for r in results:
            p = r["payload"]
            parts.append(
                f"Table: {p.get('table_name', 'N/A')} (DB: {p.get('database', 'N/A')})\n"
                f"Type: {p.get('table_type', 'N/A')} | "
                f"Quality: {p.get('quality_pct', 0)}% | "
                f"Domain: {p.get('business_domain', 'N/A')} | "
                f"Golden: {'Yes' if p.get('is_golden_source') else 'No'} | "
                f"Update: {p.get('update_frequency', 'N/A')}\n"
                f"Description: {p.get('description', 'N/A')[:200]}"
            )

        result = "\n\n".join(parts)
        context.log_retrieval(
            tool_name="filter_search",
            tool_input={"filters": filters, "top_k": top_k},
            result_summary=f"Found {len(results)} tables",
        )

        return result, {"tables_found": len(results), "results": results}
