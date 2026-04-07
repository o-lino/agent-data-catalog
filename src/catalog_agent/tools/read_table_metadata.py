"""Read full table metadata tool."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext

logger = logging.getLogger(__name__)


class ReadTableMetadataTool(BaseTool):
    """Read complete metadata for specific tables."""

    def __init__(self, tables_cache: dict[str, Any]) -> None:
        self.tables_cache = tables_cache

    @property
    def name(self) -> str:
        return "read_table_metadata"

    def get_schema(self) -> dict:
        return {
            "name": "read_table_metadata",
            "description": (
                "Read the complete metadata of specific tables by their IDs. "
                "ALWAYS use this before answering to verify table details. "
                "Search results only show summaries."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "table_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of table IDs to read",
                    },
                },
                "required": ["table_ids"],
            },
        }

    def execute(
        self, context: AgentContext, table_ids: list[str],
    ) -> tuple[str, dict]:
        parts = []
        new_tables_read: list[str] = []
        already_read: list[str] = []

        for tid in table_ids:
            if context.has_read_table(tid):
                already_read.append(tid)
                parts.append(f"\n{'='*80}")
                parts.append(f"[Table: {tid}]")
                parts.append("(Already read)")
                continue

            table = self.tables_cache.get(tid)
            if not table:
                parts.append(f"\n[Table: {tid}] - Not found in cache")
                continue

            cols_info = []
            for col in table.columns:
                pk_marker = " [PK]" if col.is_primary_key else ""
                cols_info.append(
                    f"  - {col.name} ({col.data_type}){pk_marker}: {col.description}",
                )

            cols_text = "\n".join(cols_info[:30])
            if len(table.columns) > 30:
                cols_text += f"\n  ... and {len(table.columns) - 30} more columns"

            tt = table.table_type if isinstance(table.table_type, str) else table.table_type.value
            parts.extend([
                f"\n{'='*80}",
                f"[Table: {table.table_id}]",
                f"Name: {table.table_name}",
                f"Database: {table.database}",
                f"Schema: {table.schema_name}",
                f"Description: {table.description}",
                f"Type: {tt}",
                f"Golden Source: {'Yes' if table.is_golden_source else 'No'}",
                f"Domain: {table.business_domain}",
                f"Quality: {table.quality_pct}%",
                f"Access Count: {table.access_count}",
                f"Update Frequency: {table.update_frequency}",
                f"Owner: {table.owner}",
                f"Tags: {', '.join(table.tags)}",
                f"\nColumns ({len(table.columns)} total):",
                cols_text,
                f"{'='*80}",
            ])

            context.mark_table_read(tid)
            new_tables_read.append(tid)

        result = "\n".join(parts)
        context.log_retrieval(
            tool_name="read_table_metadata",
            tool_input={"table_ids": table_ids},
            result_summary=f"Read {len(new_tables_read)} tables",
        )

        return result, {
            "new_tables_read": len(new_tables_read),
            "already_read": len(already_read),
        }
