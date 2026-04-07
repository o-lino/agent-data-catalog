"""Tool registry for managing agent tools."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry for agent tools."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a tool."""
        self._tools[tool.name] = tool
        logger.debug("Registered tool: %s", tool.name)

    def get(self, name: str) -> BaseTool | None:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        """List all registered tools."""
        return list(self._tools.values())

    def get_schemas(self) -> list[dict[str, Any]]:
        """Get all tool schemas for LLM function calling."""
        return [tool.get_schema() for tool in self._tools.values()]

    def execute(
        self, name: str, context: AgentContext, **kwargs: Any,
    ) -> tuple[str, dict]:
        """Execute a tool by name."""
        tool = self.get(name)
        if not tool:
            return f"Error: Tool '{name}' not found", {"error": "not_found"}
        return tool.execute(context=context, **kwargs)
