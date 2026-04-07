"""Query expansion tool using LLM to generate variations."""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING

from catalog_agent.tools.base import BaseTool

if TYPE_CHECKING:
    from catalog_agent.core.context import AgentContext
    from catalog_agent.core.llm import GeminiClient

logger = logging.getLogger(__name__)


class QueryExpansionTool(BaseTool):
    """Generate semantic variations of a query using LLM."""

    def __init__(self, llm_client: GeminiClient) -> None:
        self.llm = llm_client

    @property
    def name(self) -> str:
        return "query_expansion"

    def get_schema(self) -> dict:
        return {
            "name": "query_expansion",
            "description": (
                "Generate semantic variations of a search query. "
                "Creates alternative phrasings, synonyms, technical terms, "
                "and domain-specific variations."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The original search query to expand",
                    },
                    "num_variations": {
                        "type": "integer",
                        "description": "Number of variations (default: 3, max: 5)",
                        "default": 3,
                    },
                },
                "required": ["query"],
            },
        }

    def execute(
        self, context: AgentContext, query: str, num_variations: int = 3,
    ) -> tuple[str, dict]:
        num_variations = min(num_variations, 5)

        prompt = (
            f"Generate {num_variations} semantic variations of this data catalog "
            f"search query.\n\n"
            f'Original query: "{query}"\n\n'
            f"Generate variations that would help find database tables. Include:\n"
            f"- Synonyms and alternative phrasings\n"
            f'- Technical terms (e.g., "churn" -> "attrition", "evasao")\n'
            f"- Domain-specific terminology\n"
            f"- Related concepts\n\n"
            f"Return ONLY a JSON array of strings, nothing else. "
            f'Example: ["variation 1", "variation 2", "variation 3"]'
        )

        try:
            response = self.llm.generate_text(prompt)

            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                variations = json.loads(json_match.group())
            else:
                variations = [
                    line.strip().strip('"').strip("- ")
                    for line in response.split("\n")
                    if line.strip()
                ]
                variations = [v for v in variations if v and len(v) > 2][:num_variations]

            result = "\n".join(f"{i+1}. {v}" for i, v in enumerate(variations))

            context.log_retrieval(
                tool_name="query_expansion",
                tool_input={"query": query, "num_variations": num_variations},
                result_summary=f"Generated {len(variations)} variations",
            )

            return result, {"variations": variations}

        except Exception as e:
            logger.error("Query expansion failed: %s", e)
            return f"Error generating variations: {e}", {"error": str(e)}
