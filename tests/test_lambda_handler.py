import json
import pytest
from unittest.mock import MagicMock, patch
from src.lambda_function import lambda_handler

def test_lambda_handler_missing_query():
    event = {}
    response = lambda_handler(event, None)
    assert response["statusCode"] == 400
    body = json.loads(response["body"])
    assert "Missing 'query' parameter" in body["error"]

def test_lambda_handler_missing_query_in_string_body():
    event = {"body": "{}"}
    response = lambda_handler(event, None)
    assert response["statusCode"] == 400

@patch("src.lambda_function.get_agent")
def test_lambda_handler_success(mock_get_agent):
    # Setup mock agent
    mock_agent = MagicMock()
    mock_response = MagicMock()
    mock_response.message = "Aqui estão as tabelas."
    mock_response.iterations_used = 2
    mock_response.tokens_used = 1500
    mock_agent.run.return_value = mock_response
    mock_get_agent.return_value = mock_agent

    event = {"query": "buscar tabelas financeiras"}
    response = lambda_handler(event, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["message"] == "Aqui estão as tabelas."
    assert body["iterations_used"] == 2
    assert body["tokens_used"] == 1500

    # Ensure agent was called with correct query
    mock_agent.run.assert_called_once_with("buscar tabelas financeiras")

@patch("src.lambda_function.get_agent")
def test_lambda_handler_exception(mock_get_agent):
    mock_get_agent.side_effect = Exception("Simulated fatal error")

    event = {"query": "buscar tabelas financeiras"}
    response = lambda_handler(event, None)

    assert response["statusCode"] == 500
    body = json.loads(response["body"])
    assert "Simulated fatal error" in body["error"]
