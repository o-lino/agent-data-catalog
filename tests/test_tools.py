import pytest
from unittest.mock import MagicMock

from catalog_agent.tools.keyword_search import KeywordSearchTool
from catalog_agent.tools.semantic_search import SemanticSearchTool
from catalog_agent.tools.filter_search import FilterSearchTool
from catalog_agent.tools.validated_search_lookup import ValidatedSearchLookup
from catalog_agent.tools.read_table_metadata import ReadTableMetadataTool
from catalog_agent.core.models import Table, Column



def test_keyword_search_tool(dummy_tables_cache):
    tool = KeywordSearchTool(tables_cache=dummy_tables_cache)
    assert tool.name == "keyword_search"
    
    context = MagicMock()
    result, _ = tool.execute(context, keywords=["dummy_table"])
    assert "dummy_table" in result
    
    result_fail, _ = tool.execute(context, keywords=["not_exists"])
    assert "No tables found" in result_fail

def test_semantic_search_tool(mock_qdrant_client, mock_gemini_embedder):
    from catalog_agent.index.vector_store import VectorStore
    vs = VectorStore()
    tool = SemanticSearchTool(vector_store=vs, embedder=mock_gemini_embedder)
    
    context = MagicMock()
    result, _ = tool.execute(context, query="test semantic")
    assert "fact_sales" in result # Mocado em conftest.py para retornar fact_sales

def test_filter_search_tool(mock_qdrant_client):
    from catalog_agent.index.vector_store import VectorStore
    vs = VectorStore()
    tool = FilterSearchTool(vector_store=vs)
    
    context = MagicMock()
    result, _ = tool.execute(context, business_domain="Vendas", table_type="SOR", is_golden_source=True)
    # Filter search by itself doesn't use query vector, but our vector_store requires a query_vector?
    # Actually wait, filter search tool might be calling search_tables with zero_vector.
    assert "fact_sales" in result

def test_read_table_metadata_tool(dummy_tables_cache):
    tool = ReadTableMetadataTool(tables_cache=dummy_tables_cache)
    
    context = MagicMock()
    context.has_read_table.return_value = False
    result, _ = tool.execute(context, table_ids=["tbl-test-1"])
    assert "dummy_table" in result
    assert "PK" in result

def test_validated_search_lookup(mock_qdrant_client, mock_gemini_embedder):
    from catalog_agent.index.vector_store import VectorStore
    vs = VectorStore()
    tool = ValidatedSearchLookup(vector_store=vs, embedder=mock_gemini_embedder)
    
    context = MagicMock()
    result, _ = tool.execute(context, query="val query")
    assert "0.95" in result # Score mocked in conftest
