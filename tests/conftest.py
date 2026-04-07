import os
import pytest
from unittest.mock import MagicMock, patch
from catalog_agent.core.models import Table, Column

# Injeta variáveis de ambiente neutras e constantes para testes
@pytest.fixture(autouse=True)
def _set_env_vars():
    os.environ["GEMINI_API_KEY"] = "fake-gemini-key"
    os.environ["QDRANT_URL"] = "http://fake-qdrant:6333"
    os.environ["QDRANT_API_KEY"] = "fake-qdrant-key"
    yield
    # Limpeza, embora para testes locais fake env são ok mantermos

@pytest.fixture
def mock_qdrant_client():
    with patch("catalog_agent.index.vector_store.QdrantClient") as MockClient:
        client_instance = MockClient.return_value
        
        # Mocks para o collection info
        collection_info_mock = MagicMock()
        collection_info_mock.points_count = 100
        client_instance.get_collection.return_value = collection_info_mock
        
        # Mocks para os responses de search ficticios
        def _fake_search(*args, **kwargs):
            mock_result = MagicMock()
            mock_result.id = "tbl-123"
            mock_result.score = 0.95
            mock_result.payload = {
                "table_id": "tbl-123",
                "table_name": "fact_sales",
                "business_domain": "Vendas",
                "table_type": "SOR",
                "is_golden_source": True,
                "columns": [{"name": "revenue", "data_type": "FLOAT", "description": "Receita"}]
            }
            return [mock_result]
            
        client_instance.search.side_effect = _fake_search
        yield client_instance

@pytest.fixture
def mock_gemini_embedder():
    with patch("catalog_agent.embedder.gemini_embedder.GeminiEmbedder") as MockEmbedder:
        embedder_inst = MockEmbedder.return_value
        embedder_inst.embed_text.return_value = [0.1] * 3072
        yield embedder_inst

@pytest.fixture
def mock_gemini_client():
    with patch("catalog_agent.core.llm.GeminiClient") as MockLLM:
        llm_inst = MockLLM.return_value
        
        # Mock LLM chat session generating valid tool call or texts
        class FakeResponse:
            def __init__(self, text):
                self.text = text
                self.function_calls = [] 
                
        llm_inst.chat.return_value = FakeResponse("mocked response without tools")
        yield llm_inst

@pytest.fixture
def dummy_tables_cache():
    tbl = Table(
        table_id="tbl-test-1",
        table_name="dummy_table",
        database="db1",
        schema_name="public",
        table_type="SOR",
        is_golden_source=True,
        columns=[Column(name="id", data_type="INT", description="PK")]
    )
    return {"tbl-test-1": tbl}
