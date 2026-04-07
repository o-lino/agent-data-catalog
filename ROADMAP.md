# Data Catalog Agent — Implementation Roadmap

## Overview

- **Total Tasks:** 34
- **Total Phases:** 6
- **Estimated Duration:** 4 weeks
- **Approach:** Spec-Driven Development (SDD)
- **Scale:** 60K+ tables, ~900K vectors

---

## Phase 1: Foundation (Week 1)

### Task 1.1: Setup do Projeto
- **Descrição:** Estrutura inicial, pyproject.toml, .env.example, .gitignore
- **Arquivos:** `pyproject.toml`, `.env.example`, `.gitignore`
- **Dependências:** Nenhuma
- **Critério de Aceitação:** `uv sync` instala todas as dependências sem erro

### Task 1.2: Config Management
- **Descrição:** Config centralizada com validação Pydantic, carrega .env + YAML
- **Arquivos:** `src/catalog_agent/config.py`
- **Dependências:** Task 1.1
- **Critério de Aceitação:** Carrega config de .env + YAML com defaults e validação

### Task 1.3: Core Models (Pydantic)
- **Descrição:** Models para Table, Column, ColumnGroup, ValidatedSearch, ProductDataMapping, SearchResult, AgentResponse
- **Arquivos:** `src/catalog_agent/core/models.py`
- **Dependências:** Task 1.1
- **Critério de Aceitação:** Todos os models com validação, serialization, type hints

### Task 1.4: Gemini LLM Client
- **Descrição:** Cliente Gemini com tool calling, cost tracking, retry
- **Arquivos:** `src/catalog_agent/core/llm.py`
- **Dependências:** Task 1.2
- **Critério de Aceitação:** Chat completion com tool calling, cost calculation, error handling

---

## Phase 2: Ingestion Pipeline (Week 1-2)

### Task 2.1: Data Mesh Connector
- **Descrição:** Conexão com Data Mesh para extrair metadados de tabelas
- **Arquivos:** `src/catalog_agent/ingest/datamesh_connector.py`
- **Dependências:** Task 1.3
- **Critério de Aceitação:** Conecta ao Data Mesh, extrai lista de tabelas + colunas + metadados

### Task 2.2: Metadata Extractor
- **Descrição:** Extrai e normaliza metadados das tabelas
- **Arquivos:** `src/catalog_agent/ingest/metadata_extractor.py`
- **Dependências:** Task 2.1
- **Critério de Aceitação:** Metadados normalizados no schema Table

### Task 2.3: Metadata Enricher
- **Descrição:** Enriquece metadados pobres via LLM (gera descrições, infere colunas)
- **Arquivos:** `src/catalog_agent/ingest/metadata_enricher.py`
- **Dependências:** Task 2.2, Task 1.4
- **Critério de Aceitação:** Tabelas sem descrição têm descrição gerada; colunas sem descrição têm descrição inferida

### Task 2.4: Column Grouper
- **Descrição:** Agrupa colunas semanticamente para tabelas com 100+ colunas
- **Arquivos:** `src/catalog_agent/ingest/column_grouper.py`
- **Dependências:** Task 2.2
- **Critério de Aceitação:** Colunas agrupadas por conceito (identificadores, endereços, valores, datas, etc)

### Task 2.5: Validated Searches Connector
- **Descrição:** Conecta à tabela de buscas validadas
- **Arquivos:** `src/catalog_agent/ingest/validated_searches_connector.py`
- **Dependências:** Task 1.3
- **Critério de Aceitação:** Extrai buscas validadas com embeddings e metadados

### Task 2.6: Products Data Connector
- **Descrição:** Conecta à tabela de produtos x melhores dados
- **Arquivos:** `src/catalog_agent/ingest/products_data_connector.py`
- **Dependências:** Task 1.3
- **Critério de Aceitação:** Extrai mapeamentos produto→tabelas com embeddings

---

## Phase 3: Embedding & Index (Week 2)

### Task 3.1: Gemini Embedder
- **Descrição:** BaseEmbedder + gemini-embedding-2-preview implementation
- **Arquivos:** `src/catalog_agent/embedder/base.py`, `src/catalog_agent/embedder/gemini_embedder.py`
- **Dependências:** Task 1.2
- **Critério de Aceitação:** Encode batch de textos → embeddings 3072-d normalizados

### Task 3.2: Table Indexer
- **Descrição:** Indexa tabelas com multi-vector (table-level + column-level + column-group)
- **Arquivos:** `src/catalog_agent/index/table_indexer.py`
- **Dependências:** Task 2.4, Task 3.1
- **Critério de Aceitação:** Cada tabela indexada com 3 níveis de embeddings no Qdrant

### Task 3.3: Qdrant Vector Store
- **Descrição:** Operações CRUD no Qdrant com filtros e collections múltiplas
- **Arquivos:** `src/catalog_agent/index/vector_store.py`
- **Dependências:** Task 3.1
- **Critério de Aceitação:** Upsert, search com filtros, delete em 5 collections

### Task 3.4: Column Group Indexer
- **Descrição:** Indexa column groups separadamente para busca por grupo
- **Arquivos:** `src/catalog_agent/index/column_group_indexer.py`
- **Dependências:** Task 3.2
- **Critério de Aceitação:** Column groups indexados com referência à tabela pai

### Task 3.5: Validated Searches Indexer
- **Descrição:** Indexa buscas validadas no Qdrant
- **Arquivos:** `src/catalog_agent/index/validated_searches_indexer.py`
- **Dependências:** Task 2.5, Task 3.1
- **Critério de Aceitação:** Buscas validadas indexadas com embedding da query

### Task 3.6: Products Data Indexer
- **Descrição:** Indexa mapeamentos produto→dados no Qdrant
- **Arquivos:** `src/catalog_agent/index/products_data_indexer.py`
- **Dependências:** Task 2.6, Task 3.1
- **Critério de Aceitação:** Mapeamentos indexados com embeddings de produto e conceito

---

## Phase 4: A-RAG Tools (Week 3)

### Task 4.1: Base Tool + Registry
- **Descrição:** BaseTool interface + ToolRegistry
- **Arquivos:** `src/catalog_agent/tools/base.py`, `src/catalog_agent/tools/registry.py`
- **Dependências:** Task 1.3, Task 1.4
- **Critério de Aceitação:** Register, execute, get_schema para qualquer tool

### Task 4.2: Keyword Search Tool
- **Descrição:** Busca por match exato em nomes de tabela, coluna, database, tags
- **Arquivos:** `src/catalog_agent/tools/keyword_search.py`
- **Dependências:** Task 4.1
- **Critério de Aceitação:** keywords → tabelas rankeadas com snippets de match

### Task 4.3: Semantic Search Tool
- **Descrição:** Busca semântica multi-nível (table + column + column-group)
- **Arquivos:** `src/catalog_agent/tools/semantic_search.py`
- **Dependências:** Task 4.1, Task 3.2
- **Critério de Aceitação:** query → tabelas rankeadas por similaridade semântica combinada

### Task 4.4: Filter Search Tool
- **Descrição:** Filtros estruturados (tipo, domínio, qualidade, golden source, tempestividade)
- **Arquivos:** `src/catalog_agent/tools/filter_search.py`
- **Dependências:** Task 4.1, Task 3.3
- **Critério de Aceitação:** filters → tabelas que batem nos critérios estruturados

### Task 4.5: Validated Search Lookup
- **Descrição:** Lookup de buscas previamente validadas por similaridade semântica
- **Arquivos:** `src/catalog_agent/tools/validated_search_lookup.py`
- **Dependências:** Task 4.1, Task 3.5
- **Critério de Aceitação:** query → buscas validadas similares com tabelas recomendadas

### Task 4.6: Product Data Lookup
- **Descrição:** Lookup de mapeamentos produto→tabelas
- **Arquivos:** `src/catalog_agent/tools/product_data_lookup.py`
- **Dependências:** Task 4.1, Task 3.6
- **Critério de Aceitação:** produto/conceito → tabelas mapeadas com prioridade

### Task 4.7: Read Table Metadata
- **Descrição:** Metadados completos da tabela (todas as propriedades + colunas)
- **Arquivos:** `src/catalog_agent/tools/read_table_metadata.py`
- **Dependências:** Task 4.1
- **Critério de Aceitação:** table_ids → metadados completos, com context tracker

### Task 4.8: Table Diff Tool
- **Descrição:** Compara tabelas semanticamente similares e detecta diferenças
- **Arquivos:** `src/catalog_agent/tools/table_diff.py`
- **Dependências:** Task 4.1
- **Critério de Aceitação:** 2 table_ids → diff de colunas, tipos, descrições

### Task 4.9: Query Expansion Tool
- **Descrição:** LLM gera variações conceituais da query focadas em dados
- **Arquivos:** `src/catalog_agent/tools/query_expansion.py`
- **Dependências:** Task 4.1, Task 1.4
- **Critério de Aceitação:** query → 3-5 variações (sinônimos, termos técnicos, domínios)

---

## Phase 5: Agent (Week 3-4)

### Task 5.1: Agent Context
- **Descrição:** AgentContext com retrieval log, table tracking, token budget
- **Arquivos:** `src/catalog_agent/core/context.py`
- **Dependências:** Task 1.3
- **Critério de Aceitação:** Track read tables, retrieval logs, token counts, iterations

### Task 5.2: ReAct Agent Base
- **Descrição:** Loop ReAct com tool calling, token budget, max loops
- **Arquivos:** `src/catalog_agent/agent/base.py`
- **Dependências:** Task 5.1, Task 4.1
- **Critério de Aceitação:** Loop action→observation→reasoning, force answer no limite

### Task 5.3: Catalog System Prompt
- **Descrição:** Prompt específico para identificação de tabelas de dados
- **Arquivos:** `src/catalog_agent/agent/prompts/catalog.txt`
- **Dependências:** Task 5.2
- **Critério de Aceitação:** Agente entende que deve encontrar TABELAS, não responder perguntas

### Task 5.4: Confidence Scorer
- **Descrição:** Score de confiança baseado em evidências multi-fonte
- **Arquivos:** `src/catalog_agent/agent/confidence.py`
- **Dependências:** Task 5.2
- **Critério de Aceitação:** Score 0-100% com justificativa (semantic, validation, product, etc)

### Task 5.5: Portfolio Coverage Analyzer
- **Descrição:** Detecta tabelas parciais vs consolidadas e recomenda abordagem
- **Arquivos:** `src/catalog_agent/agent/portfolio_analyzer.py`
- **Dependências:** Task 5.2
- **Critério de Aceitação:** Identifica parciais, consolidadas, e recomenda com tradeoffs

### Task 5.6: Domain Disambiguator
- **Descrição:** Identifica domínio implícito na query e separa resultados por domínio
- **Arquivos:** `src/catalog_agent/agent/domain_disambiguator.py`
- **Dependências:** Task 5.2
- **Critério de Aceitação:** Query ambígua → resultados agrupados por domínio com explicação

---

## Phase 6: Search Engine + CLI + Tests (Week 4)

### Task 6.1: Hybrid Search Engine
- **Descrição:** Orquestra todas as tools, merge results com 13-component scoring
- **Arquivos:** `src/catalog_agent/search/engine.py`
- **Dependências:** Task 4.2-4.6
- **Critério de Aceitação:** Hybrid scoring com todos os 13 componentes ponderados

### Task 6.2: Reranker
- **Descrição:** Cross-encoder reranking dos top-50 resultados
- **Arquivos:** `src/catalog_agent/search/reranker.py`
- **Dependências:** Task 6.1
- **Critério de Aceitação:** 50 resultados → reordenados por relevância cruzada

### Task 6.3: Deduplication Engine
- **Descrição:** Detecta e remove tabelas >95% similares, mantém a mais completa
- **Arquivos:** `src/catalog_agent/search/deduplication.py`
- **Dependências:** Task 6.1
- **Critério de Aceitação:** Tabelas duplicadas consolidadas com nota de diferença

### Task 6.4: Timeliness Scorer
- **Descrição:** Ajusta ranking baseado na tempestividade necessária vs disponível
- **Arquivos:** `src/catalog_agent/search/timeliness_scorer.py`
- **Dependências:** Task 6.1
- **Critério de Aceitação:** D-0, D-1, D-n considerados no score final

### Task 6.5: Ingest Script
- **Descrição:** Pipeline completo: Data Mesh → enrich → embed → index
- **Arquivos:** `scripts/ingest.py`
- **Dependências:** Phase 2 + Phase 3
- **Critério de Aceitação:** `uv run scripts/ingest.py` processa todas as tabelas do Data Mesh

### Task 6.6: CLI Interativo
- **Descrição:** Interface de busca via Typer
- **Arquivos:** `cli/search.py`
- **Dependências:** Phase 5 + Task 6.2
- **Critério de Aceitação:** `uv run cli/search.py` → prompt interativo → resultados formatados

### Task 6.7: Evaluation Script
- **Descrição:** Recall@K, precision, latency measurement
- **Arquivos:** `scripts/evaluate.py`
- **Dependências:** Task 6.6
- **Critério de Aceitação:** Dataset de teste → métricas de recall@1, recall@5, avg latency

### Task 6.8: Test Suite
- **Descrição:** Tests unitários para todos os componentes
- **Arquivos:** `tests/`
- **Dependências:** All previous tasks
- **Critério de Aceitação:** > 80% coverage, todos os tests passam

---

## Dependency Graph

```
Phase 1 (Foundation)
├── 1.1 ──┬── 1.2 ── 1.4 ──┬── 4.1 ──┬── 4.2 ──┐
│         │                 │         ├── 4.3 ──┤
│         │                 │         ├── 4.4 ──┤
│         │                 │         ├── 4.5 ──┤
│         │                 │         ├── 4.6 ──┤
│         │                 │         ├── 4.7   │
│         │                 │         ├── 4.8   │
│         │                 │         └── 4.9   │
│         │                 │                   │
│         │                 └── 3.1 ──┬── 3.2 ──┬── 3.4
│         │                           ├── 3.3   │
│         │                           ├── 3.5   │
│         │                           └── 3.6   │
│         │                                   │
│         └── 1.3 ──┬── 2.1 ── 2.2 ──┬── 2.3 ──┘
│                   │                 ├── 2.4 ──┘
│                   │                 ├── 2.5 ── 3.5
│                   │                 └── 2.6 ── 3.6
│                   │
│                   └── 5.1 ── 5.2 ──┬── 5.3
│                                    ├── 5.4
│                                    ├── 5.5
│                                    └── 5.6
│
Phase 2 (Ingestion) ──────────────────────────────┘
Phase 3 (Embedding) ──────────────────────────────┘
Phase 4 (Tools) ──────────────────────────────────┘
Phase 5 (Agent) ──────────────────────────────────┘
Phase 6 (Search + CLI)
├── 6.1 ──┬── 6.2 ── 6.6 ── 6.7
│         ├── 6.3
│         └── 6.4
├── 6.5 (depends on Phase 2+3)
└── 6.8 (depends on all)
```

## Execution Order (Parallelizable)

```
Week 1:
  [Parallel] 1.1
  [After 1.1] 1.2, 1.3
  [After 1.2] 1.4
  [After 1.3] 2.1
  [After 2.1] 2.2
  [After 2.2] 2.3, 2.4 (parallel)
  [After 1.3] 2.5, 2.6 (parallel)

Week 2:
  [After 1.2] 3.1
  [After 2.4 + 3.1] 3.2
  [After 3.1] 3.3
  [After 3.2] 3.4
  [After 2.5 + 3.1] 3.5
  [After 2.6 + 3.1] 3.6

Week 3:
  [After 1.3 + 1.4] 4.1
  [After 4.1] 4.2, 4.4, 4.7, 4.8 (parallel)
  [After 4.1 + 3.2] 4.3
  [After 4.1 + 3.5] 4.5
  [After 4.1 + 3.6] 4.6
  [After 4.1 + 1.4] 4.9
  [After 1.3] 5.1
  [After 5.1 + 4.1] 5.2
  [After 5.2] 5.3, 5.4, 5.5, 5.6 (parallel)

Week 4:
  [After 4.2-4.6] 6.1
  [After 6.1] 6.2, 6.3, 6.4 (parallel)
  [After Phase 2+3] 6.5
  [After Phase 5 + 6.2] 6.6
  [After 6.6] 6.7
  [After all] 6.8
```

## 7 Problemas Críticos Endereçados

| # | Problema | Tasks que Resolvem |
|---|---|---|
| P1 | Metadados de qualidade variável | 2.3 (Metadata Enricher) |
| P2 | Tabelas com 500+ colunas | 2.4 (Column Grouper), 3.4 (Column Group Indexer) |
| P3 | Mesmo conceito em tabelas diferentes | 4.3 (Semantic Search com contexto), 5.6 (Domain Disambiguator) |
| P4 | Informações parciais de carteira | 5.5 (Portfolio Coverage Analyzer) |
| P5 | Tabelas quase idênticas | 4.8 (Table Diff), 6.3 (Deduplication Engine) |
| P6 | Mesma conceito, tempestividade diferente | 6.4 (Timeliness Scorer) |
| P7 | Mesmo conceito, domínios diferentes | 5.6 (Domain Disambiguator), 4.4 (Filter Search) |
