import json
import pytest
from unittest.mock import MagicMock

from catalog_agent.core.context import AgentContext

from catalog_agent.agent.base import CatalogAgent
from catalog_agent.tools.registry import ToolRegistry
from catalog_agent.tools.keyword_search import KeywordSearchTool

def test_assertiveness_direct_answer(mock_gemini_client, dummy_tables_cache):
    # Setup
    registry = ToolRegistry()
    registry.register(KeywordSearchTool(dummy_tables_cache))
    
    context = AgentContext(max_iterations=5, max_token_budget=4000)
    agent = CatalogAgent(
        llm_client=mock_gemini_client,
        tool_registry=registry,
        system_prompt="Você é um assistente RAG",
        context=context
    )
    
    # Mock GenAI final direct response
    class FinalResponse:
        def __init__(self, txt):
            self.text = txt
            self.function_calls = []
            
    mock_gemini_client.chat.return_value = FinalResponse("A tabela dummy_table serve para vendas.")

    response = agent.run("Qual a tabela de vendas?")
    
    assert response.justification == "A tabela dummy_table serve para vendas."
    assert response.iterations_used == 1

def test_assertiveness_with_tool_invocation(mock_gemini_client, dummy_tables_cache):
    registry = ToolRegistry()
    registry.register(KeywordSearchTool(dummy_tables_cache))
    
    context = AgentContext(max_iterations=5)
    agent = CatalogAgent(llm_client=mock_gemini_client, tool_registry=registry, system_prompt="", context=context)

    # Configuramos um ciclo onde o LLM devolve uma "tool_call" primeiro e depois uma resposta.
    call_1 = MagicMock()
    call_1.name = "keyword_search"
    call_1.args = {"keywords": ["dummy"]}
    
    res_1 = MagicMock()
    res_1.text = 'keyword_search({"keywords": ["dummy"]})'
    res_1.function_calls = [call_1]
    
    res_2 = MagicMock()
    res_2.text = "Exatamente, a dummy_table é o que você quer."
    res_2.function_calls = []

    mock_gemini_client.chat.side_effect = [res_1, res_2]

    response = agent.run("Busque pela tabela dummy")
    
    assert "dummy_table é o que você quer" in response.justification
    assert response.iterations_used == 2
