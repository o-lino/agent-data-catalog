# Evaluation Results Summary

## Baseline: English Model (all-MiniLM-L6-v2)

| Metric | Overall | Easy | Medium | Hard | Very Hard |
|---|---|---|---|---|---|
| **R@1** | 50.0% | 89.5% | 0.0% | 50.0% | 22.2% |
| **R@5** | 58.3% | 94.7% | 20.0% | 60.0% | 22.2% |
| **MRR** | 0.547 | 0.925 | 0.095 | 0.550 | 0.249 |
| **Latency P50** | 9.5ms | - | - | - | - |

### By Category
| Category | R@1 | R@5 |
|---|---|---|
| Direct Entity | 89.5% | 94.7% |
| Domain+Type | 0.0% | 20.0% |
| Column-Based | 50.0% | 60.0% |
| Conceptual | 22.2% | 22.2% |

## Tier 1: Enhanced Pipeline (English Model)

| Metric | Overall | Easy | Medium | Hard | Very Hard |
|---|---|---|---|---|---|
| **R@1** | 45.8% | 89.5% | 10.0% | 30.0% | 11.1% |
| **R@5** | 56.3% | 94.7% | 20.0% | 50.0% | 22.2% |
| **MRR** | 0.496 | 0.911 | 0.154 | 0.359 | 0.195 |
| **Latency P50** | 55.6ms | - | - | - | - |

### What Improved
- **Domain+Type**: 0% → 10% R@1 (filter search working)
- **Entity**: No regression (89.5% maintained)

### What Regressed
- **Column-Based**: 50% → 30% R@1 (column-first weights too aggressive)
- **Conceptual**: 22% → 11% R@1 (misclassification as entity)

## Tier 1: Enhanced Pipeline (Multilingual Model)

| Metric | Overall | Easy | Medium | Hard | Very Hard |
|---|---|---|---|---|---|
| **R@1** | 35.4% | 57.9% | 10.0% | 30.0% | 22.2% |
| **R@5** | 43.8% | 63.2% | 10.0% | 50.0% | 33.3% |
| **MRR** | 0.409 | 0.622 | 0.114 | 0.415 | 0.283 |
| **Latency P50** | 70.1ms | - | - | - | - |

The multilingual model performed worse overall because the table descriptions are already in Portuguese, so the English model was already adequate. The multilingual model's different vector space caused ranking changes that didn't improve entity matching.

## Key Learnings

1. **Table-level embeddings are sufficient for entity queries** (89.5% R@1)
2. **Column-level embeddings add noise, not signal** when fused naively
3. **Filter search works** but only for queries with explicit filter terms
4. **Query expansion without LLM doesn't help** conceptual queries
5. **The biggest gap is Domain+Type queries** (0-10% R@1) - these need structured filter parsing
6. **The embedding model is NOT the bottleneck** - English model works fine for Portuguese descriptions

## What Would Actually Move the Needle

1. **Better intent classification** - correctly routing queries to the right strategy
2. **LLM-powered query expansion** - Gemini generating Portuguese variations
3. **Optimized fusion weights** - grid search on test dataset
4. **Richer table descriptions** - current descriptions are generic templates
5. **The full A-RAG ReAct agent** - iterative search with tool selection
