"""Keyword search tool for exact text matching."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext

logger = logging.getLogger(__name__)


class KeywordSearchTool(BaseTool):
    """Search tables by exact keyword matching in names, columns, tags."""

    def __init__(self, tables_cache: dict[str, Any]) -> None:
        self.tables_cache = tables_cache

    @property
    def name(self) -> str:
        return "keyword_search"

    def get_schema(self) -> dict[str, Any]:
        return {
            "name": "keyword_search",
            "description": (
                "Search for database tables using exact keyword matching. "
                "Searches in table names, column names, database names, and tags. "
                "Use SHORT, SPECIFIC terms (1-3 words max). "
                "Returns tables ranked by keyword match score."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of keywords to search. Each should be 1-3 words max.",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of top results to return (default: 5, max: 20)",
                        "default": 5,
                    },
                },
                "required": ["keywords"],
            },
        }

    def execute(
        self, context: AgentContext, keywords: list[str], top_k: int = 5,
    ) -> tuple[str, dict]:
        top_k = min(top_k, 20)
        keywords_lower = [k.lower() for k in keywords]

        scored: list[dict] = []
        for table_id, table in self.tables_cache.items():
            score = 0
            matched_keywords: list[str] = []
            matched_columns: list[str] = []

            table_name_lower = table.table_name.lower()
            for kw in keywords_lower:
                if kw in table_name_lower:
                    score += len(kw) * 3
                    if kw not in matched_keywords:
                        matched_keywords.append(kw)

            db_lower = table.database.lower()
            for kw in keywords_lower:
                if kw in db_lower:
                    score += len(kw) * 2
                    if kw not in matched_keywords:
                        matched_keywords.append(kw)

            for col in table.columns:
                col_name_lower = col.name.lower()
                col_desc_lower = col.description.lower()
                for kw in keywords_lower:
                    if kw in col_name_lower or kw in col_desc_lower:
                        score += len(kw) * 2
                        if col.name not in matched_columns:
                            matched_columns.append(col.name)
                        if kw not in matched_keywords:
                            matched_keywords.append(kw)

            for tag in table.tags:
                tag_lower = tag.lower()
                for kw in keywords_lower:
                    if kw in tag_lower:
                        score += len(kw) * 2
                        if kw not in matched_keywords:
                            matched_keywords.append(kw)

            if score > 0:
                scored.append({
                    "table_id": table_id,
                    "table": table,
                    "score": score,
                    "matched_keywords": matched_keywords,
                    "matched_columns": matched_columns[:10],
                })

        scored.sort(key=lambda x: x["score"], reverse=True)
        top_results = scored[:top_k]

        if not top_results:
            return (
                f"No tables found for keywords: {keywords}",
                {"tables_found": 0},
            )

        parts = []
        for r in top_results:
            t = r["table"]
            tt = t.table_type if isinstance(t.table_type, str) else t.table_type.value
            cols_str = ", ".join(r["matched_columns"][:5])
            parts.append(
                f"Table: {t.table_name} (DB: {t.database}, Type: {tt}, "
                f"Quality: {t.quality_pct}%, Domain: {t.business_domain})\n"
                f"Matched keywords: {', '.join(r['matched_keywords'])}\n"
                f"Matched columns: {cols_str}"
            )

        result = "\n\n".join(parts)
        context.log_retrieval(
            tool_name="keyword_search",
            tool_input={"keywords": keywords, "top_k": top_k},
            result_summary=f"Found {len(top_results)} tables",
        )

        return result, {"tables_found": len(top_results), "results": top_results}
