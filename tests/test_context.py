from catalog_agent.core.context import AgentContext

def test_agent_context_basic():
    context = AgentContext(max_iterations=5, max_token_budget=100)
    assert context.iteration_count == 0
    assert context.tokens_used == 0
    assert context.should_stop() == False
    
    context.increment_iteration()
    assert context.iteration_count == 1
    
    context.tokens_used += 50
    assert context.tokens_used == 50
    assert context.should_stop() == False
    
    context.tokens_used += 60
    assert context.tokens_used == 110
    assert context.should_stop() == True

def test_agent_context_iterations_limit():
    context = AgentContext(max_iterations=2)
    context.increment_iteration()
    context.increment_iteration()
    assert context.should_stop() == True

def test_agent_context_logging():
    context = AgentContext()
    context.log_retrieval("search", {"q": "tbl"}, "found 1")
    assert "search" in context.tools_called
    # It adds a dict to history but doesn't expose it directly except log_retrieval doesn't append to self.history, it just logs it.

def test_agent_context_tables():
    context = AgentContext()
    context.mark_table_read("table_abc")
    assert context.has_read_table("table_abc") == True
    assert context.has_read_table("table_xyz") == False

def test_agent_context_reset():
    context = AgentContext()
    context.increment_iteration()
    context.tokens_used += 100
    context.mark_table_read("table_abc")
    
    context.reset()
    assert context.iteration_count == 0
    assert context.tokens_used == 0
    assert context.has_read_table("table_abc") == False
