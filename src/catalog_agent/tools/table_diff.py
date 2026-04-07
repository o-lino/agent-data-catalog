"""Table comparison tool for detecting differences between similar tables."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext

logger = logging.getLogger(__name__)


class TableDiffTool(BaseTool):
    """Compare two tables and detect differences."""

    def __init__(self, tables_cache: dict[str, Any]) -> None:
        self.tables_cache = tables_cache

    @property
    def name(self) -> str:
        return "table_diff"

    def get_schema(self) -> dict:
        return {
            "name": "table_diff",
            "description": (
                "Compare two tables and detect differences in columns, types, "
                "and descriptions. Use when you found two very similar tables."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "table_id_a": {
                        "type": "string",
                        "description": "First table ID to compare",
                    },
                    "table_id_b": {
                        "type": "string",
                        "description": "Second table ID to compare",
                    },
                },
                "required": ["table_id_a", "table_id_b"],
            },
        }

    def execute(
        self, context: AgentContext, table_id_a: str, table_id_b: str,
    ) -> tuple[str, dict]:
        table_a = self.tables_cache.get(table_id_a)
        table_b = self.tables_cache.get(table_id_b)

        if not table_a:
            return f"Table not found: {table_id_a}", {"error": "not_found"}
        if not table_b:
            return f"Table not found: {table_id_b}", {"error": "not_found"}

        cols_a = {c.name: c for c in table_a.columns}
        cols_b = {c.name: c for c in table_b.columns}

        only_in_a = set(cols_a.keys()) - set(cols_b.keys())
        only_in_b = set(cols_b.keys()) - set(cols_a.keys())
        common = set(cols_a.keys()) & set(cols_b.keys())

        type_diffs: list[str] = []
        desc_diffs: list[str] = []
        for col_name in common:
            ca, cb = cols_a[col_name], cols_b[col_name]
            if ca.data_type != cb.data_type:
                type_diffs.append(
                    f"  {col_name}: {ca.data_type} vs {cb.data_type}",
                )
            if ca.description != cb.description:
                desc_diffs.append(
                    f"  {col_name}: '{ca.description[:50]}' vs '{cb.description[:50]}'",
                )

        max_cols = max(len(cols_a), len(cols_b))
        similarity = len(common) / max_cols if max_cols > 0 else 0

        parts = [
            f"Comparing: {table_a.table_name} vs {table_b.table_name}",
            f"Similarity: {similarity:.1%} ({len(common)} common / {max_cols} max)",
            "",
            f"Only in {table_a.table_name} ({len(only_in_a)} columns):",
            f"  {', '.join(sorted(only_in_a)) if only_in_a else '  (none)'}",
            "",
            f"Only in {table_b.table_name} ({len(only_in_b)} columns):",
            f"  {', '.join(sorted(only_in_b)) if only_in_b else '  (none)'}",
        ]

        if type_diffs:
            parts.append("\nType differences:")
            parts.extend(type_diffs)

        if desc_diffs:
            parts.append("\nDescription differences:")
            parts.extend(desc_diffs)

        result = "\n".join(parts)
        context.log_retrieval(
            tool_name="table_diff",
            tool_input={"table_id_a": table_id_a, "table_id_b": table_id_b},
            result_summary=f"Similarity: {similarity:.1%}",
        )

        return result, {
            "similarity": similarity,
            "only_in_a": list(only_in_a),
            "only_in_b": list(only_in_b),
        }
