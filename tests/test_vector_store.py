import pytest
from unittest.mock import MagicMock
from qdrant_client.models import PointStruct

from catalog_agent.index.vector_store import VectorStore

def test_vector_store_initialization(mock_qdrant_client):
    vs = VectorStore(url="http://fake-url", api_key="fake-key")
    assert vs.url == "http://fake-url"
    assert vs.tables_collection == "catalog_tables"

def test_search_tables_without_filters(mock_qdrant_client):
    vs = VectorStore()
    results = vs.search_tables([0.1]*3072, top_k=2)
    assert len(results) == 1
    assert results[0]["id"] == "tbl-123"
    assert results[0]["score"] == 0.95
    assert results[0]["payload"]["table_name"] == "fact_sales"

def test_search_tables_with_filters(mock_qdrant_client):
    vs = VectorStore()
    filters = {
        "business_domain": "Finance",
        "table_type": "SOR",
        "is_golden_source": True,
        "min_quality": 80.0
    }
    
    results = vs.search_tables([0.1]*3072, top_k=2, filters=filters)
    assert len(results) == 1
    
    # Valida que o client.search foi chamado com os construtores de Filtro corretos.
    mock_qdrant_client.search.assert_called_once()
    call_kwargs = mock_qdrant_client.search.call_args[1]
    query_filter = call_kwargs["query_filter"]
    
    assert query_filter is not None
    assert len(query_filter.must) == 4

def test_search_validated(mock_qdrant_client):
    vs = VectorStore()
    results = vs.search_validated([0.1]*3072)
    assert isinstance(results, list)

def test_search_products(mock_qdrant_client):
    vs = VectorStore()
    results = vs.search_products([0.1]*3072)
    assert isinstance(results, list)

def test_get_table_count(mock_qdrant_client):
    vs = VectorStore()
    count = vs.get_table_count()
    assert count == 100

def test_close(mock_qdrant_client):
    vs = VectorStore()
    vs.close()
    mock_qdrant_client.close.assert_called_once()
