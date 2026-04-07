"""Interactive CLI for Data Catalog Agent search."""

from __future__ import annotations

import argparse
import logging
import os
import sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import typer
from catalog_agent.config import load_config
from catalog_agent.core.context import AgentContext
from catalog_agent.core.llm import GeminiClient
from catalog_agent.agent.base import CatalogAgent
from catalog_agent.tools.registry import ToolRegistry
from catalog_agent.tools.keyword_search import KeywordSearchTool
from catalog_agent.tools.semantic_search import SemanticSearchTool
from catalog_agent.tools.filter_search import FilterSearchTool
from catalog_agent.tools.validated_search_lookup import ValidatedSearchLookup
from catalog_agent.tools.product_data_lookup import ProductDataLookup
from catalog_agent.tools.read_table_metadata import ReadTableMetadataTool
from catalog_agent.tools.table_diff import TableDiffTool
from catalog_agent.tools.query_expansion import QueryExpansionTool
from catalog_agent.index.vector_store import VectorStore
from catalog_agent.embedder.gemini_embedder import GeminiEmbedder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = typer.Typer(help="Data Catalog Agent - Find tables by intent")


def _build_agent(config):
    """Build agent with all tools."""
    api_key = config.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        logger.error("GEMINI_API_KEY not set")
        sys.exit(1)

    llm = GeminiClient(api_key=api_key, model=config.agent.model)
    embedder = GeminiEmbedder(api_key=api_key)
    vector_store = VectorStore(url=config.vector_store.url)

    # Build tables cache from vector store
    tables_cache: dict = {}
    try:
        # Search with zero vector to get all tables (limited)
        all_results = vector_store.search_tables([0.0] * 3072, top_k=1000)
        for r in all_results:
            p = r["payload"]
            from catalog_agent.core.models import Table, Column
            cols = [
                Column(name=c.get("name", ""), description=c.get("description", ""), data_type=c.get("data_type", ""))
                for c in p.get("columns", [])
            ]
            table = Table(
                table_id=p.get("table_id", r["id"]),
                table_name=p.get("table_name", ""),
                database=p.get("database", ""),
                schema_name=p.get("schema_name", ""),
                description=p.get("description", ""),
                table_type=p.get("table_type", "SOR"),
                is_golden_source=p.get("is_golden_source", False),
                business_domain=p.get("business_domain", ""),
                quality_pct=p.get("quality_pct", 0),
                access_count=p.get("access_count", 0),
                update_frequency=p.get("update_frequency", "D-1"),
                owner=p.get("owner", ""),
                tags=p.get("tags", []),
                columns=cols,
                column_groups=p.get("column_groups", {}),
            )
            tables_cache[table.table_id] = table
    except Exception as e:
        logger.warning("Could not load tables cache: %s", e)

    context = AgentContext(
        max_iterations=config.agent.max_iterations,
        max_token_budget=config.agent.max_token_budget,
    )

    registry = ToolRegistry()
    registry.register(KeywordSearchTool(tables_cache))
    registry.register(SemanticSearchTool(vector_store, embedder))
    registry.register(FilterSearchTool(vector_store))
    registry.register(ValidatedSearchLookup(vector_store, embedder))
    registry.register(ProductDataLookup(vector_store, embedder))
    registry.register(ReadTableMetadataTool(tables_cache))
    registry.register(TableDiffTool(tables_cache))
    registry.register(QueryExpansionTool(llm))

    prompt_path = os.path.join(project_root, "src", "catalog_agent", "agent", "prompts", "catalog.txt")
    system_prompt = ""
    if os.path.exists(prompt_path):
        with open(prompt_path, "r") as f:
            system_prompt = f.read()

    agent = CatalogAgent(llm, registry, system_prompt, context)
    return agent, tables_cache


@app.command()
def search(
    query: str = typer.Argument(None, help="Search query"),
    interactive: bool = typer.Option(False, "--interactive", "-i", help="Interactive mode"),
):
    """Search for tables in the data catalog."""
    config = load_config()
    agent, _ = _build_agent(config)

    if interactive or query is None:
        _interactive_mode(agent)
    else:
        _run_query(agent, query)


def _interactive_mode(agent):
    """Run interactive search loop."""
    print("\n" + "=" * 60)
    print("  Data Catalog Agent - Busca por Intencao")
    print("  Digite 'sair' para encerrar")
    print("=" * 60 + "\n")

    while True:
        try:
            query = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAte logo!")
            break

        if not query:
            continue
        if query.lower() in ("sair", "exit", "quit"):
            print("Ate logo!")
            break

        _run_query(agent, query)


def _run_query(agent, query: str):
    """Run a single query and display results."""
    print(f"\nBuscando: {query}")
    print("-" * 40)

    try:
        response = agent.run(query)
        print(f"\n{response.message}")
        print(f"\nIteracoes: {response.iterations_used} | Tokens: {response.tokens_used}")
    except Exception as e:
        logger.error("Search failed: %s", e)
        print(f"Erro na busca: {e}")


if __name__ == "__main__":
    app()
