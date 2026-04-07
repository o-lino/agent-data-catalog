# Data Catalog Agent — Technical Plan

## 1. Stack Tecnológico

| Componente | Tecnologia | Versão | Justificativa |
|---|---|---|---|
| **Linguagem** | Python | 3.11+ | Ecossistema IA/ML maduro |
| **LLM Agente** | Google Gemini `gemini-3.1-flash-lite-preview` | - | 1M ctx, tool calling nativo, $0.25/M tokens |
| **Embeddings** | Google Gemini `gemini-embedding-2-preview` | - | 3072 dim, multimodal, $0.20/M tokens |
| **Vector DB** | Qdrant | latest | 60K tabelas × ~15 colunas = ~900K vetores |
| **Data Source** | Data Mesh tables | — | Via query SQL ou API |
| **CLI** | Typer | latest | Simples, type-safe |
| **Package Manager** | uv | latest | Rápido, moderno |

## 2. Arquitetura

### 2.1 Diagrama de Alto Nível

```
INGESTÃO (batch/scheduled):
┌──────────────────────────────────────────────────────────────────────┐
│  Data Mesh Tables ──▶ Metadata Extractor ──▶ Metadata Enricher     │
│                              │                    │                 │
│                              ▼                    ▼                 │
│                       Column Grouper ──▶ Multi-Vector Embedder     │
│                              │                    │                 │
│                              ▼                    ▼                 │
│                    ┌─────────────────────────────────────┐          │
│                    │         Qdrant Vector Store         │          │
│                    │                                     │          │
│                    │  Collections:                       │          │
│                    │  - catalog_tables (table-level)     │          │
│                    │  - catalog_columns (column-level)   │          │
│                    │  - catalog_col_groups (group-level) │          │
│                    │  - validated_searches               │          │
│                    │  - products_data                    │          │
│                    └─────────────────────────────────────┘          │
│                                                                     │
│  Buscas Validadas ──▶ Validated Search Indexer ──▶ Qdrant          │
│  Produtos x Dados ──▶ Products Data Indexer ──▶ Qdrant             │
└──────────────────────────────────────────────────────────────────────┘

BUSCA (per-query):
┌──────────────────────────────────────────────────────────────────────┐
│  Usuário ──▶ Agente ReAct (gemini-3.1-flash-lite-preview)           │
│                                                                     │
│  8 Tools disponíveis:                                               │
│  ├── keyword_search (nomes de tabelas, colunas, database, tags)     │
│  ├── semantic_search (descrições table + column + group level)      │
│  ├── filter_search (tipo, domínio, qualidade, golden, tempestividade)│
│  ├── validated_search_lookup (queries validadas previamente)        │
│  ├── product_data_lookup (mapeamento produto → tabelas)             │
│  ├── read_table_metadata (metadados completos da tabela)            │
│  ├── table_diff (compara tabelas similares)                         │
│  └── query_expansion (variações conceituais via LLM)                │
│                                                                     │
│  Analyzers (internos ao agente):                                    │
│  ├── portfolio_analyzer (parcial vs consolidada)                    │
│  └── domain_disambiguator (separa por domínio de negócio)           │
│                                                                     │
│  Hybrid Scoring (13 componentes):                                   │
│  semantic_table(0.20) + semantic_column(0.15) + semantic_group(0.05)│
│  + keyword(0.10) + quality(0.06) + golden(0.06) + popularity(0.03) │
│  + filter(0.03) + validation(0.08) + product(0.06)                 │
│  + domain(0.06) + timeliness(0.06) + coverage(0.06)                │
│  - duplication_penalty(0.05)                                        │
│                                                                     │
│  Reranker → Top-50 → Top-5 → Resultado com evidências              │
└──────────────────────────────────────────────────────────────────────┘
```

### 2.2 Data Models

#### Table (entidade principal)
```json
{
  "table_id": "db_comercial_dim_cliente",
  "table_name": "dim_cliente",
  "database": "db_comercial",
  "schema_name": "comercial",
  "description": "Dimensão de clientes com dados cadastrais e comportamentais",
  "table_type": "SOR",
  "is_golden_source": true,
  "business_domain": "comercial",
  "quality_pct": 97.5,
  "access_count": 15420,
  "update_frequency": "D-1",
  "last_updated": "2026-04-03T23:00:00Z",
  "owner": "equipe-comercial",
  "tags": ["cliente", "cadastro", "dimensão"],
  "columns": [
    {
      "name": "sk_cliente",
      "description": "Chave substituta do cliente",
      "data_type": "BIGINT",
      "is_primary_key": true
    },
    {
      "name": "cpf_cliente",
      "description": "CPF do cliente",
      "data_type": "VARCHAR(11)",
      "is_primary_key": false
    }
  ],
  "column_groups": {
    "identificadores": ["sk_cliente", "cpf_cliente"],
    "dados_cadastrais": ["nm_cliente", "email_cliente", "dt_nascimento"],
    "dados_comportamentais": ["vl_potencial_compra", "nr_churn_risk"]
  }
}
```

#### ValidatedSearch
```json
{
  "id": 1,
  "search_query": "dados de churn de clientes",
  "search_query_embedding": [0.12, -0.34, ...],
  "recommended_table_id": "db_comercial_fct_churn_v2",
  "validation_status": "validated",
  "validated_by": "both",
  "validator_name": "João Silva",
  "validation_count": 15,
  "rejection_count": 2,
  "validated_at": "2026-03-05T10:00:00Z",
  "created_at": "2025-12-01T08:00:00Z",
  "is_stale": false,
  "alternative_tables": [
    {"table_id": "db_comercial_fct_churn_novo_ml", "reason": "mais colunas", "votes": 3}
  ],
  "notes": "fct_churn_v2 é a oficial, mas fct_churn_novo_ml tem mais features de ML",
  "business_context": "Análise de retenção de clientes do produto Cartão Premium"
}
```

#### ProductDataMapping
```json
{
  "id": 1,
  "product_name": "Score de Crédito",
  "product_domain": "risco",
  "product_description": "Produto de scoring de crédito para aprovação de empréstimos",
  "product_embedding": [0.45, -0.12, ...],
  "required_data_concept": "Dados cadastrais do cliente",
  "required_data_embedding": [0.23, 0.56, ...],
  "best_table_id": "db_comercial_dim_cliente_completo",
  "best_table_reason": "Golden source, qualidade 99%, contém todos os campos cadastrais",
  "table_priority": 1,
  "validation_status": "validated",
  "validated_by": "Maria Santos",
  "validated_at": "2026-03-15T14:00:00Z",
  "is_stale": false,
  "fallback_table_id": "db_cadastro_pessoa_fisica",
  "notes": "Usar dim_cliente_completo como primary. Fallback: pessoa_fisica se indisponível."
}
```

### 2.3 Embedding Strategy (Multi-Vector)

```python
# 1. TABLE-LEVEL EMBEDDING (1 por tabela)
table_text = f"""
Table: dim_cliente
Database: db_comercial
Description: Dimensão de clientes com dados cadastrais e comportamentais
Domain: comercial
Type: SOR
Golden Source: Yes
Columns: sk_cliente (BIGINT), cpf_cliente (VARCHAR), nm_cliente (VARCHAR), email_cliente (VARCHAR)
Tags: cliente, cadastro, dimensão
"""
table_embedding = gemini_embedder.embed(table_text)

# 2. COLUMN-LEVEL EMBEDDINGS (N por tabela, 1 por coluna)
for col in columns:
    col_text = f"{col.name}: {col.description} (type: {col.data_type})"
    col_embedding = gemini_embedder.embed(col_text)

# 3. COLUMN-GROUP EMBEDDINGS (M por tabela, 1 por grupo)
for group_name, group_cols in column_groups.items():
    group_text = f"{group_name}: {', '.join(group_cols)}"
    group_embedding = gemini_embedder.embed(group_text)
```

### 2.4 Metadata Enrichment Pipeline

```python
def enrich_table_metadata(table: Table) -> Table:
    """Enriquece metadados pobres antes do embedding."""
    
    # 1. Se tabela não tem descrição, gera via LLM
    if not table.description:
        table.description = llm.generate_table_description(
            table_name=table.table_name,
            columns=[c.name for c in table.columns],
            column_types=[c.data_type for c in table.columns],
            database=table.database
        )
    
    # 2. Para colunas sem descrição, infere pelo nome
    for col in table.columns:
        if not col.description:
            col.description = llm.infer_column_description(
                column_name=col.name,
                data_type=col.data_type,
                table_context=table.table_name
            )
    
    # 3. Para tabelas 500+ colunas, agrupa semanticamente
    if len(table.columns) > 100:
        table.column_groups = column_grouper.group(table.columns)
    
    return table
```

### 2.5 Hybrid Scoring (13 Componentes)

```
Final Score = (semantic_table_score    × 0.20)
            + (semantic_column_score    × 0.15)
            + (semantic_group_score     × 0.05)
            + (keyword_score            × 0.10)
            + (quality_bonus            × 0.06)
            + (golden_source_bonus      × 0.06)
            + (access_popularity        × 0.03)
            + (filter_match_bonus       × 0.03)
            + (validation_boost         × 0.08)
            + (product_boost            × 0.06)
            + (domain_alignment         × 0.06)
            + (timeliness_alignment     × 0.06)
            + (coverage_bonus           × 0.06)
            - (duplication_penalty      × 0.05)
```

### 2.6 Estrutura do Projeto

```
02-Catalogo/
├── .specify/
│   ├── memory/constitution.md
│   └── specs/catalog-agent/{spec.md, plan.md, tasks.md}
├── src/catalog_agent/
│   ├── config.py
│   ├── core/{context.py, llm.py, models.py}
│   ├── ingest/
│   │   ├── datamesh_connector.py
│   │   ├── metadata_extractor.py
│   │   ├── metadata_enricher.py
│   │   ├── column_grouper.py
│   │   ├── validated_searches_connector.py
│   │   └── products_data_connector.py
│   ├── embedder/{base.py, gemini_embedder.py}
│   ├── index/
│   │   ├── vector_store.py
│   │   ├── table_indexer.py
│   │   ├── column_group_indexer.py
│   │   ├── validated_searches_indexer.py
│   │   └── products_data_indexer.py
│   ├── tools/
│   │   ├── base.py, registry.py
│   │   ├── keyword_search.py
│   │   ├── semantic_search.py
│   │   ├── filter_search.py
│   │   ├── validated_search_lookup.py
│   │   ├── product_data_lookup.py
│   │   ├── read_table_metadata.py
│   │   ├── table_diff.py
│   │   └── query_expansion.py
│   ├── agent/
│   │   ├── base.py
│   │   ├── confidence.py
│   │   ├── portfolio_analyzer.py
│   │   ├── domain_disambiguator.py
│   │   └── prompts/catalog.txt
│   └── search/
│       ├── engine.py
│       ├── reranker.py
│       ├── deduplication.py
│       └── timeliness_scorer.py
├── scripts/{ingest.py, evaluate.py}
├── cli/search.py
├── tests/
├── data/{sample_tables/, evaluations/}
├── configs/default.yaml
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

### 2.7 Configuração

```yaml
embedding:
  model: gemini-embedding-2-preview
  dimensions: 3072
  batch_size: 32
  normalize: true
  table_level: true
  column_level: true
  column_group_level: true

agent:
  model: gemini-3.1-flash-lite-preview
  max_iterations: 10
  max_token_budget: 128000
  temperature: 0.0

search:
  top_k: 5
  max_top_k: 50
  hybrid_weights:
    semantic_table: 0.20
    semantic_column: 0.15
    semantic_group: 0.05
    keyword: 0.10
    quality: 0.06
    golden_source: 0.06
    access_popularity: 0.03
    filter_match: 0.03
    validation: 0.08
    product: 0.06
    domain: 0.06
    timeliness: 0.06
    coverage: 0.06
  duplication_penalty: 0.05
  duplication_threshold: 0.95
  rrf_k: 60
  rerank_top_n: 50

vector_store:
  provider: qdrant
  url: http://localhost:6333
  collections:
    tables: catalog_tables
    columns: catalog_columns
    column_groups: catalog_col_groups
    validated_searches: validated_searches
    products_data: products_data
  distance: cosine

datamesh:
  connection_type: sql
  # Configuração da conexão

enrichment:
  llm_model: gemini-3.1-flash-lite-preview
  min_description_length: 50
  column_group_threshold: 100
  stale_threshold_days: 90
```

### 2.8 Riscos e Mitigações

| Risco | Impacto | Mitigação |
|---|---|---|
| Gemini API rate limit | Alto | Retry com exponential backoff, batch processing |
| Qdrant indisponível | Alto | Sem fallback viável para 60K tabelas — monitoramento ativo |
| Agente loop infinito | Alto | max_iterations=10 + token_budget check |
| Metadados muito pobres | Alto | Metadata enricher via LLM como fallback |
| 500+ colunas diluem embedding | Alto | Column grouping semântico |
| Tabelas duplicadas no resultado | Médio | Deduplication engine com diff detection |
| Query muito vaga | Médio | Query expansion + domain disambiguation |
| Buscas validadas desatualizadas | Médio | Staleness detection (90 dias) com boost reduzido |
| Embedding 3072-d = storage alto | Baixo | Qdrant com HNSW index, quantização |
