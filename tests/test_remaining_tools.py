import pytest
from unittest.mock import MagicMock
from catalog_agent.tools.table_diff import TableDiffTool
from catalog_agent.tools.product_data_lookup import ProductDataLookup
from catalog_agent.tools.query_expansion import QueryExpansionTool

def test_table_diff_tool():
    qdrant = MagicMock()
    # Mock search_tables
    qdrant.search_tables.return_value = [
        MagicMock(payload={"table_name": "t1", "columns": []})
    ]
    tool = TableDiffTool(qdrant)
    res, _ = tool.execute(MagicMock(), table1_id="t1", table2_id="t2")
    assert "t1" in str(res)
    
def test_product_data_lookup():
    qdrant = MagicMock()
    qdrant.search_products.return_value = []
    tool = ProductDataLookup(qdrant, MagicMock())
    res, _ = tool.execute(MagicMock(), product_name="p1")
    assert "No products" in str(res)

def test_query_expansion():
    llm = MagicMock()
    llm.generate_text.return_value = "exp1, exp2"
    tool = QueryExpansionTool(llm)
    res, _ = tool.execute(MagicMock(), query="q1")
    assert "exp1" in str(res)
