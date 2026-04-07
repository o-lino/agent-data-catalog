import json
import os
import logging
from typing import Any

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

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Instâncias globais p/ manter o estado "Warm" entre execuções do Lambda
_agent = None


def get_agent() -> CatalogAgent:
    global _agent
    if _agent is not None:
        return _agent

    config = load_config()
    api_key = config.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set")

    # Qdrant URL defaults
    qdrant_url = os.getenv("QDRANT_URL", config.vector_store.url)
    qdrant_api_key = os.getenv("QDRANT_API_KEY", config.vector_store.api_key)

    llm = GeminiClient(api_key=api_key, model=config.agent.model)
    embedder = GeminiEmbedder(api_key=api_key)
    vector_store = VectorStore(url=qdrant_url, api_key=qdrant_api_key)

    # Build tables cache from vector store
    tables_cache: dict = {}
    try:
        # Search with zero vector to get all tables limits
        all_results = vector_store.search_tables([0.0] * 3072, top_k=5000)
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
        logger.info(f"Loaded {len(tables_cache)} tables into cache.")
    except Exception as e:
        logger.warning(f"Could not load tables cache: {e}")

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

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    prompt_path = os.path.join(project_root, "src", "catalog_agent", "agent", "prompts", "catalog.txt")
    system_prompt = ""
    if os.path.exists(prompt_path):
        with open(prompt_path, "r", encoding="utf-8") as f:
            system_prompt = f.read()

    _agent = CatalogAgent(llm, registry, system_prompt, context)
    return _agent


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """
    AWS Lambda handler function.
    Expected event payload:
    {
        "query": "qual tabela mostra dados de vendas e estoque?"
    }
    """
    try:
        # Extrai a string de busca (suporta API Gateway payload stringificado tb)
        body = event
        if "body" in event and isinstance(event["body"], str):
            body = json.loads(event["body"])
            
        query = body.get("query", "")
        
        if not query:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Missing 'query' parameter."})
            }

        logger.info(f"Received query: {query}")

        agent = get_agent()
        response = agent.run(query)

        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": response.message,
                "iterations_used": response.iterations_used,
                "tokens_used": response.tokens_used
            })
        }
    except Exception as e:
        logger.exception("Error processing request")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
