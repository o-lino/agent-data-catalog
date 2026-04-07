"""ReAct agent for data catalog table discovery."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from catalog_agent.core.context import AgentContext
from catalog_agent.core.llm import GeminiClient
from catalog_agent.core.models import AgentResponse
from catalog_agent.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class CatalogAgent:
    """ReAct agent for data catalog table discovery.

    Args:
        llm_client: GeminiClient instance.
        tool_registry: ToolRegistry with all tools registered.
        system_prompt: System prompt text.
        context: AgentContext for tracking state.
    """

    def __init__(
        self,
        llm_client: GeminiClient,
        tool_registry: ToolRegistry,
        system_prompt: str,
        context: AgentContext,
    ) -> None:
        self.llm = llm_client
        self.tools = tool_registry
        self.system_prompt = system_prompt
        self.context = context

    def run(self, query: str) -> AgentResponse:
        """Run the agent on a query.

        Args:
            query: User's search query.

        Returns:
            AgentResponse with results.
        """
        self.context.reset()
        self.context.query = query
        logger.info("Agent starting for query: %s...", query[:100])

        messages: list[dict[str, str]] = [{"role": "user", "content": query}]

        while not self.context.should_stop():
            self.context.increment_iteration()
            logger.info("Agent iteration %d", self.context.iteration_count)

            try:
                response = self.llm.chat(
                    messages=messages,
                    system_instruction=self.system_prompt,
                )

                response_text = response.text or ""
                messages.append({"role": "assistant", "content": response_text})

                # Check for tool calls in the response
                tool_calls = self._extract_tool_calls(response_text)

                if tool_calls:
                    for tool_call in tool_calls:
                        tool_result = self._execute_tool_call(tool_call)
                        messages.append({"role": "user", "content": tool_result})
                    continue

                # No tool calls = final answer
                return AgentResponse(
                    success=True,
                    query=query,
                    results=[],
                    justification=response_text,
                    confidence=self._extract_confidence(response_text),
                    iterations_used=self.context.iteration_count,
                    tokens_used=self.context.tokens_used,
                    tools_called=list(self.context.tools_called),
                )

            except Exception as e:
                logger.error(
                    "Agent error on iteration %d: %s",
                    self.context.iteration_count, e,
                )
                return AgentResponse(
                    success=False,
                    query=query,
                    justification=f"Agent error: {e}",
                    iterations_used=self.context.iteration_count,
                    tokens_used=self.context.tokens_used,
                    tools_called=list(self.context.tools_called),
                )

        # Forced to stop
        return AgentResponse(
            success=True,
            query=query,
            justification=(
                "I've searched thoroughly but couldn't find a definitive match. "
                "Please try rephrasing your query with more specific terms."
            ),
            confidence=0.3,
            iterations_used=self.context.iteration_count,
            tokens_used=self.context.tokens_used,
            tools_called=list(self.context.tools_called),
        )

    def _extract_tool_calls(self, response: str) -> list[dict[str, Any]]:
        """Extract tool calls from LLM response."""
        calls: list[dict[str, Any]] = []

        # Try JSON array of tool calls
        json_match = re.search(r'\[\s*\{.*\}\s*\]', response, re.DOTALL)
        if json_match:
            try:
                parsed = json.loads(json_match.group())
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                pass

        # Try single JSON object
        json_match = re.search(r'\{[^{}]*"tool"[^{}]*\}', response, re.DOTALL)
        if json_match:
            try:
                calls.append(json.loads(json_match.group()))
            except json.JSONDecodeError:
                pass

        # Try pattern: TOOL_NAME(args)
        for match in re.finditer(r'(\w+)\((.+?)\)', response):
            tool_name = match.group(1)
            args_str = match.group(2)
            try:
                args = json.loads(args_str)
                calls.append({"tool": tool_name, **args})
            except json.JSONDecodeError:
                pass

        return calls

    def _execute_tool_call(self, tool_call: dict[str, Any]) -> str:
        """Execute a single tool call."""
        tool_name = tool_call.pop("tool", None)
        if not tool_name:
            return "Error: No tool name specified in tool call"

        kwargs = {k: v for k, v in tool_call.items() if k != "context"}
        result_text, metadata = self.tools.execute(
            tool_name, self.context, **kwargs,
        )

        query_val = kwargs.get("query", kwargs.get("keywords", kwargs.get("table_ids", "")))
        self.context.log_retrieval(
            tool_name=tool_name,
            tool_input=kwargs,
            result_summary=f"Found {metadata.get('tables_found', metadata.get('searches_found', 0))} results",
        )

        return result_text

    def _extract_confidence(self, response: str) -> float:
        """Extract confidence percentage from response."""
        match = re.search(r'(\d+)%', response)
        if match:
            return float(match.group(1)) / 100.0
        return 0.5
