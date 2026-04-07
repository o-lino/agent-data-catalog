"""Agent context tracker for retrieval logs, table tracking, and token budget."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from catalog_agent.core.models import RetrievalLog

logger = logging.getLogger(__name__)


class AgentContext:
    """Tracks state during agent execution.

    Maintains retrieval logs, tracks which tables have been read,
    monitors token usage, and counts iterations.

    Args:
        max_iterations: Maximum number of agent iterations.
        max_token_budget: Maximum token budget for the session.
    """

    def __init__(
        self,
        max_iterations: int = 10,
        max_token_budget: int = 128000,
    ) -> None:
        self.max_iterations = max_iterations
        self.max_token_budget = max_token_budget
        self.iteration_count: int = 0
        self.tokens_used: int = 0
        self.read_tables: set[str] = set()
        self.retrieval_logs: list[RetrievalLog] = []
        self.tools_called: list[str] = []
        self.query: str = ""
        self._start_time: str = datetime.now(timezone.utc).isoformat()

    def log_retrieval(
        self,
        tool_name: str,
        tool_input: dict[str, str | int | float | bool | list | dict],
        result_summary: str,
        tokens_used: int = 0,
    ) -> None:
        """Log a retrieval action.

        Args:
            tool_name: Name of the tool that was called.
            tool_input: Input parameters passed to the tool.
            result_summary: Brief summary of the tool's output.
            tokens_used: Number of tokens consumed by this call.
        """
        log_entry = RetrievalLog(
            tool_name=tool_name,
            tool_input=tool_input,
            result_summary=result_summary,
            timestamp=datetime.now(timezone.utc).isoformat(),
            tokens_used=tokens_used,
        )
        self.retrieval_logs.append(log_entry)
        self.tokens_used += tokens_used
        if tool_name not in self.tools_called:
            self.tools_called.append(tool_name)
        logger.debug(
            "Retrieval logged: tool=%s, tokens=%d, total=%d",
            tool_name,
            tokens_used,
            self.tokens_used,
        )

    def mark_table_read(self, table_id: str) -> None:
        """Mark a table as having been read by the agent.

        Args:
            table_id: The table identifier.
        """
        self.read_tables.add(table_id)
        logger.debug("Table marked as read: %s", table_id)

    def has_read_table(self, table_id: str) -> bool:
        """Check if a table has already been read.

        Args:
            table_id: The table identifier.

        Returns:
            True if the table has been read, False otherwise.
        """
        return table_id in self.read_tables

    def increment_iteration(self) -> None:
        """Increment the iteration counter."""
        self.iteration_count += 1
        logger.debug("Iteration %d/%d", self.iteration_count, self.max_iterations)

    def is_budget_exceeded(self) -> bool:
        """Check if token budget has been exceeded.

        Returns:
            True if the token budget is exceeded.
        """
        return self.tokens_used >= self.max_token_budget

    def is_iteration_limit_reached(self) -> bool:
        """Check if the maximum iteration count has been reached.

        Returns:
            True if the iteration limit is reached.
        """
        return self.iteration_count >= self.max_iterations

    def should_stop(self) -> bool:
        """Check if the agent should stop iterating.

        Returns:
            True if either budget or iteration limit is exceeded.
        """
        return self.is_budget_exceeded() or self.is_iteration_limit_reached()

    def reset(self) -> None:
        """Reset the context for a new query."""
        self.iteration_count = 0
        self.tokens_used = 0
        self.read_tables.clear()
        self.retrieval_logs.clear()
        self.tools_called.clear()
        self._start_time = datetime.now(timezone.utc).isoformat()
