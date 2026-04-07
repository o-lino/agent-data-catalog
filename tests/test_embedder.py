import pytest
from unittest.mock import MagicMock, patch
from catalog_agent.embedder.gemini_embedder import GeminiEmbedder

@pytest.fixture
def mock_gemini():
    with patch("catalog_agent.embedder.gemini_embedder.genai.Client") as mock_client:
        client_instance = mock_client.return_value
        yield client_instance

def test_gemini_embedder_init(mock_gemini):
    embedder = GeminiEmbedder(api_key="fake")
    assert embedder.model == "gemini-embedding-001"

def test_gemini_embedder_embed(mock_gemini):
    embedder = GeminiEmbedder(api_key="fake")
    mock_response = MagicMock()
    mock_response.embeddings = [MagicMock(values=[0.1, 0.2, 0.3])]
    mock_gemini.models.embed_content.return_value = mock_response
    
    vec = embedder.embed("teste")
    assert vec == [0.1, 0.2, 0.3]

def test_gemini_embedder_embed_batch(mock_gemini):
    embedder = GeminiEmbedder(api_key="fake")
    mock_response = MagicMock()
    mock_response.embeddings = [
        MagicMock(values=[0.1, 0.2]),
        MagicMock(values=[0.3, 0.4])
    ]
    mock_gemini.models.embed_content.return_value = mock_response
    
    vecs = embedder.embed_batch(["doc1", "doc2"])
    assert len(vecs) == 2
    assert vecs[0] == [0.1, 0.2]
    assert vecs[1] == [0.3, 0.4]

def test_gemini_embedder_cache(mock_gemini):
    embedder = GeminiEmbedder(api_key="fake")
    mock_response = MagicMock()
    mock_response.embeddings = [MagicMock(values=[0.1, 0.2, 0.3])]
    mock_gemini.models.embed_content.return_value = mock_response
    
    vec1 = embedder.embed("cache_me")
    
    embedder.embed_batch(["test1", "test2"])
    
    # embed_content should be called twice (embed and embed_batch)
    assert mock_gemini.models.embed_content.call_count == 2
