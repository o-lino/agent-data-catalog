"""Base tool interface for A-RAG agent."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext


class BaseTool(ABC):
    """Abstract base class for agent tools."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name."""
        ...

    @abstractmethod
    def get_schema(self) -> dict[str, Any]:
        """Return tool schema for LLM function calling."""
        ...

    @abstractmethod
    def execute(self, context: AgentContext, **kwargs: Any) -> tuple[str, dict]:
        """Execute the tool. Returns (result_text, metadata)."""
        ...
