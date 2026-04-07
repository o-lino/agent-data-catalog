import pytest
from unittest.mock import MagicMock, patch
from catalog_agent.core.llm import GeminiClient
from catalog_agent.core.context import AgentContext

@pytest.fixture
def mock_gemini():
    with patch("catalog_agent.core.llm.genai.Client") as mock_client:
        client_instance = mock_client.return_value
        yield client_instance

def test_gemini_client_init(mock_gemini):
    client = GeminiClient(api_key="fake", max_token_budget=1000)
    assert client.model == "gemini-3.1-flash-lite-preview"

def test_gemini_client_chat(mock_gemini):
    client = GeminiClient(api_key="fake")
    mock_response = MagicMock()
    mock_response.text = "Hello world"
    mock_response.usage_metadata.total_token_count = 10
    
    mock_gemini.models.generate_content.return_value = mock_response
    
    messages = [{"role": "user", "content": "Hello"}]
    res = client.chat(messages, system_instruction="System")
    assert res.text == "Hello world"

def test_gemini_client_context_budget(mock_gemini):
    context = AgentContext(max_token_budget=10)
    client = GeminiClient(api_key="fake", max_token_budget=10)
    
    mock_response = MagicMock()
    mock_response.text = "Too many tokens"
    mock_response.usage_metadata.prompt_token_count = 10
    mock_response.usage_metadata.candidates_token_count = 10
    mock_gemini.models.generate_content.return_value = mock_response
    
    messages = [{"role": "user", "content": "Hello"}]
    client.chat(messages)
    
    assert client.total_tokens_used == 20
    assert client.check_budget_remaining() == 0
    with pytest.raises(RuntimeError):
        client.chat(messages)
