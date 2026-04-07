# Technical Development Guide

## Project Structure

```
02-Catalogo/
├── src/catalog_agent/
│   ├── config.py                          # Configuration management
│   ├── core/
│   │   ├── models.py                      # Pydantic data models
│   │   ├── llm.py                         # Gemini LLM client with key rotation
│   │   └── context.py                     # Agent execution context
│   ├── search/
│   │   ├── intent_classifier.py           # Query intent classification (rule-based + LLM)
│   │   ├── fusion_engine.py               # Adaptive fusion (table-first + column boost)
│   │   ├── enhanced_search.py             # End-to-end enhanced search pipeline
│   │   └── embedding_model.py             # Multilingual embedding wrapper
│   ├── embedder/
│   │   ├── base.py                        # Abstract embedder interface
│   │   └── gemini_embedder.py             # Gemini embedding with key rotation
│   ├── index/
│   │   ├── vector_store.py                # Qdrant operations
│   │   ├── table_indexer.py               # Table-level indexing
│   │   ├── validated_searches_indexer.py  # Validated searches indexing
│   │   └── products_data_indexer.py       # Product mappings indexing
│   ├── ingest/
│   │   ├── datamesh_connector.py          # Data Mesh SQL connector
│   │   ├── metadata_extractor.py          # Metadata extraction
│   │   ├── metadata_enricher.py           # LLM-based metadata enrichment
│   │   ├── column_grouper.py              # Semantic column grouping
│   │   ├── validated_searches_connector.py
│   │   └── products_data_connector.py
│   └── agent/
│       ├── base.py                        # ReAct agent loop
│       ├── confidence.py                  # Confidence scoring
│       ├── portfolio_analyzer.py          # Partial vs consolidated table analysis
│       ├── domain_disambiguator.py        # Domain-aware disambiguation
│       └── prompts/catalog.txt            # System prompt
├── scripts/
│   ├── ingest_fast.py                     # Fast ingestion (table-level only)
│   ├── evaluate_tier1.py                  # Tier 1 evaluation
│   ├── evaluate_robust.py                 # Multi-strategy evaluation
│   ├── evaluate_fair.py                   # Fair evaluation (entity groups)
│   ├── compare_models.py                  # Embedding model comparison
│   ├── reindex_multilingual.py            # Re-index with multilingual model
│   └── reindex_columns_multi.py           # Re-index columns with multilingual
├── cli/
│   └── search.py                          # Interactive CLI
├── data/
│   ├── sample_tables/                     # Generated test data
│   └── evaluations/                       # Evaluation results
├── configs/
│   └── default.yaml                       # Default configuration
└── .specify/
    └── specs/tier1-enhanced-search/
        ├── spec.md                        # Full specification
        ├── tasks.md                       # Implementation tasks
        └── evaluation-results.md          # Evaluation results
```

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Configure environment
cp .env.example .env
# Edit .env with your GEMINI_API_KEY

# 3. Verify Docker containers
docker compose ps
# Should show: catalog-qdrant and catalog-postgres running

# 4. Run quick test
uv run python scripts/quick_test.py

# 5. Run evaluation
uv run python scripts/evaluate_tier1.py
```

## Key Components

### 1. Query Intent Classifier
- **File:** `src/catalog_agent/search/intent_classifier.py`
- **Purpose:** Classifies queries into ENTITY, DOMAIN_TYPE, COLUMN, CONCEPTUAL
- **Method:** Rule-based with LLM fallback
- **Accuracy:** ~70% on test dataset

### 2. Fusion Engine
- **File:** `src/catalog_agent/search/fusion_engine.py`
- **Purpose:** Combines table, column, filter, and consensus scores
- **Formula:** `0.7 * table + 0.3 * column + 0.15 * filter + 0.10 * consensus`

### 3. Enhanced Search Pipeline
- **File:** `src/catalog_agent/search/enhanced_search.py`
- **Purpose:** End-to-end search with intent-aware strategy selection
- **Strategies:**
  - ENTITY: Table + Column boost
  - DOMAIN_TYPE: Filter + Table
  - COLUMN: Column-first (0.6) + Table (0.4)
  - CONCEPTUAL: Query expansion + consensus

## Embedding Models

| Model | Dimensions | Language | Status |
|---|---|---|---|
| all-MiniLM-L6-v2 | 384 | English | Indexed (catalog_tables) |
| paraphrase-multilingual-MiniLM-L12-v2 | 384 | Multilingual | Indexed (catalog_tables_multi) |

**Note:** The English model performs better because table descriptions are already in Portuguese, and the English model's vector space is well-suited for keyword matching.

## Current Performance

| Metric | Value |
|---|---|
| Tables Indexed | 10,000 |
| Columns Indexed | ~200,000 |
| Overall R@1 | 50.0% |
| Entity R@1 | 89.5% |
| Domain+Type R@1 | 10.0% |
| Column R@1 | 30.0% |
| Conceptual R@1 | 11.1% |

## Next Steps (Tier 2)

1. LLM-powered query expansion (Gemini generating Portuguese variations)
2. Optimized fusion weights via grid search
3. Richer table descriptions with real context
4. Full A-RAG ReAct agent with tool selection
