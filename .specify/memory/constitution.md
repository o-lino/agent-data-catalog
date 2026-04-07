# Data Catalog Agent Constitution

## Architecture
- Agentic retrieval (A-RAG) como padrão central
- Multi-vector retrieval: table-level + column-level + column-group embeddings
- ReAct loop com token budget control
- Separação clara: ingestão ≠ busca ≠ agente
- 3 fontes de sinal: catálogo de tabelas + buscas validadas + produtos x dados
- Hybrid scoring com 13 componentes ponderados

## Technology Stack
- Python 3.11+
- Google Gemini `gemini-3.1-flash-lite-preview` para agente (tool calling nativo, 1M ctx)
- Google Gemini `gemini-embedding-2-preview` para embeddings (3072 dim, multimodal)
- Qdrant para vector store (obrigatório — 60K+ tabelas × ~15 colunas = ~900K vetores)
- Typer para CLI

## Code Standards
- Type hints em todas as funções públicas
- Pydantic models para dados estruturados
- Docstrings em todas as classes e métodos públicos
- Logging estruturado (não print)
- Error handling explícito (não bare except)
- Ruff para linting, mypy para type checking

## Performance
- Embeddings: batch processing (batch_size=32)
- Busca: hybrid 13-component scoring com reranking
- Agente: max_loops=10, max_token_budget=128000
- Cache de queries frequentes
- Deduplicação de tabelas similares (>95% overlap)

## Security
- API keys via .env (nunca hardcoded)
- Rate limiting em chamadas de API
- Validação de input do usuário
- Retry com exponential backoff

## Data Quality Handling
- Metadados pobres são enriquecidos via LLM antes do embedding
- Colunas sem descrição têm descrição inferida pelo nome + contexto
- Tabelas com 500+ colunas são agrupadas semanticamente
- Tabelas parciais vs consolidadas são diferenciadas explicitamente
- Tempestividade (D-0, D-1, D-n) é fator de ranking ativo
- Domínio de negócio é fator de disambiguação

## Testing
- pytest como framework
- Coverage mínimo: 80%
- Tests unitários para cada componente
- Tests de integração para pipeline completo
