# SPEC: Tier 1 - Enhanced Search Pipeline
## Data Catalog Agent — A-RAG Search Optimization

---

## 1. Context & Motivation

### 1.1 Current State
- **10,000 tables** indexed in Qdrant with table-level embeddings
- **106,000 column vectors** indexed for column-level search
- **48 test queries** across 4 difficulty levels and 4 categories
- **Baseline performance**: 50.0% R@1, 58.3% R@5, MRR 0.547

### 1.2 Problem Statement
The current search pipeline uses **semantic-only retrieval** which fails on three critical query types:

| Query Type | % of Queries | Current R@1 | Root Cause |
|---|---|---|---|
| Domain+Type filters | 21% | **0.0%** | Semantic search ignores "SOR", "golden source" |
| Conceptual/vague | 19% | **22.2%** | "clientes saindo" ≠ embedding of "churn" |
| Column-specific | 21% | 50.0% | Table embedding dilutes column signal |

### 1.3 Target
- **R@1: 50% → 65%** (+15pp)
- **R@5: 58% → 75%** (+17pp)
- **MRR: 0.55 → 0.65**
- **Latency: < 500ms** per query (acceptable for internal tool)

---

## 2. Architecture Overview

### 2.1 Current Pipeline (Baseline)
```
Query → Embed → Qdrant Search → Top-K Results
```

### 2.2 Enhanced Pipeline (Tier 1)
```
Query
  │
  ├──▶ Query Intent Classifier ──────────────────────────────┐
  │     (rule-based + LLM fallback)                          │
  │     ↓                                                    │
  │     Intent: {type, domain, columns, concepts}            │
  │                                                          │
  ├──▶ Query Expander (LLM) ─────────────────────────────────┤
  │     If conceptual → generate 3-5 variations              │
  │                                                          │
  ├──▶ Parallel Search Executors ────────────────────────────┤
  │     │                                                    │
  │     ├── Table Search (semantic) ───┐                     │
  │     │                              │                     │
  │     ├── Column Search (semantic) ──┤                     │
  │     │                              │                     │
  │     └── Filter Search (Qdrant) ────┤                     │
  │                                    │                     │
  │     ↓                              │                     │
  │     Per-query result sets          │                     │
  │                                    │                     │
  └──▶ Adaptive Fusion Engine ◄────────┘
        │
        ├── Table-first scoring (0.7 table + 0.3 column boost)
        ├── Filter match bonus
        ├── Query consensus voting (multi-query)
        │
        ↓
        Ranked Results → Final Output
```

---

## 3. Component Specifications

### 3.1 Query Intent Classifier

**Purpose:** Classify the query type to select the optimal search strategy.

**Input:** User query string

**Output:** `QueryIntent` dataclass

```python
@dataclass
class QueryIntent:
    query_type: QueryType  # ENTITY, DOMAIN_TYPE, COLUMN, CONCEPTUAL
    detected_domain: str | None
    detected_table_type: str | None  # SOR, SOT, SPEC
    detected_golden_source: bool | None
    detected_min_quality: float | None
    detected_update_frequency: str | None
    column_keywords: list[str]
    entity_keywords: list[str]
    conceptual_terms: list[str]
    confidence: float  # 0.0-1.0
```

**Classification Rules:**

| Pattern | Detected Intent |
|---|---|
| Contains "SOR", "SOT", "SPEC" | `DOMAIN_TYPE` |
| Contains "golden source" | filter: `is_golden_source=true` |
| Contains "qualidade acima de X%" | filter: `min_quality=X` |
| Contains "D-0", "D-1", "D-2" | filter: `update_frequency` |
| Contains "coluna", "campo", "tem coluna de" | `COLUMN` |
| Contains domain names (comercial, financeiro, etc) | detected_domain |
| Entity names (churn, cliente, produto, etc) | `ENTITY` |
| Vague descriptions, no specific terms | `CONCEPTUAL` |

**Fallback:** If rule-based confidence < 0.5, use LLM to classify.

### 3.2 Query Expander

**Purpose:** Generate semantic variations for conceptual queries.

**Trigger:** Only when `QueryIntent.query_type == CONCEPTUAL` or confidence < 0.5.

**LLM Expansion Prompt:**
```
You are a data catalog assistant. Generate 3-5 alternative search queries
for the following user request. The user is looking for database tables.

Original query: "{query}"
Detected intent: {intent_summary}

Generate variations that:
1. Include technical terms and synonyms
2. Include domain-specific terminology
3. Include related entity names (table names, column names)
4. Include abbreviations and common aliases

Return ONLY a JSON array of strings. Example:
["churn de clientes", "customer attrition", "tabela de cancelamento"]
```

**Consensus Strategy:**
- Execute search for each variation
- Tables appearing in multiple results get a consensus bonus
- `consensus_score = count_appearances / total_variations`

### 3.3 Search Executors

#### 3.3.1 Table Search (unchanged)
- Embed query → Qdrant table collection → Top-20 results
- Returns: `list[TableResult]` with scores

#### 3.3.2 Column Search (enhanced)
- Embed query → Qdrant column collection → Top-50 results
- **Aggregate to table level:** `max_column_score_per_table`
- Returns: `dict[table_id, max_score]`

#### 3.3.3 Filter Search (NEW)
- Extract filters from `QueryIntent`
- Apply as Qdrant payload filters
- Combine with semantic search (filtered semantic search)
- Returns: `list[TableResult]` with filter match bonus

### 3.4 Adaptive Fusion Engine

**Purpose:** Combine results from multiple search strategies with optimal weighting.

**Algorithm: Table-First with Column Boost**

```python
def adaptive_fusion(
    table_results: list[TableResult],
    column_scores: dict[str, float],
    filter_results: list[TableResult] | None,
    consensus_scores: dict[str, float] | None,
    intent: QueryIntent,
) -> list[SearchResult]:

    # Index table results by ID
    table_scores = {r.table_id: r.score for r in table_results}
    all_table_ids = set(table_scores.keys()) | set(column_scores.keys())

    results = []
    for table_id in all_table_ids:
        t_score = table_scores.get(table_id, 0.0)
        c_score = column_scores.get(table_id, 0.0)

        # Table-first fusion
        base_score = 0.7 * t_score + 0.3 * c_score

        # Filter match bonus
        filter_bonus = 0.0
        if filter_results:
            for fr in filter_results:
                if fr.table_id == table_id:
                    filter_bonus = 0.15
                    break

        # Consensus bonus (multi-query agreement)
        consensus_bonus = 0.0
        if consensus_scores:
            consensus_bonus = consensus_scores.get(table_id, 0.0) * 0.10

        final_score = base_score + filter_bonus + consensus_bonus

        results.append(SearchResult(
            table_id=table_id,
            score=final_score,
            breakdown={
                "table_score": t_score,
                "column_score": c_score,
                "filter_bonus": filter_bonus,
                "consensus_bonus": consensus_bonus,
            }
        ))

    return sorted(results, key=lambda r: r.score, reverse=True)
```

**Weight Rationale:**
- `0.7 table`: Table embeddings capture full context (proven 50% R@1)
- `0.3 column`: Column signals boost specific matches (proven 60% R@1 on hard queries)
- `+0.15 filter`: Filter matches are high-signal (user explicitly asked for SOR/golden/etc)
- `+0.10 consensus`: Multi-query agreement is strong evidence

### 3.5 Strategy Router

**Purpose:** Select which search strategies to execute based on intent.

| Intent Type | Strategies Executed |
|---|---|
| `ENTITY` | Table Search + Column Boost |
| `DOMAIN_TYPE` | Filter Search + Table Search |
| `COLUMN` | Column Search + Table Search |
| `CONCEPTUAL` | Query Expansion → Multi-Query Table Search → Consensus |
| Unknown | All strategies (fallback) |

---

## 4. Data Flow

### 4.1 Happy Path: "tabela com dados de churn de clientes"

```
1. Intent Classification:
   → type: ENTITY (confidence: 0.9)
   → entity_keywords: ["churn", "clientes"]

2. Query Expansion: SKIPPED (not conceptual)

3. Search Execution:
   → Table Search: "tabela com dados de churn de clientes"
     → Top-1: fct_churn (score: 0.52)

   → Column Search: same query
     → Top columns: fl_churn, vl_risco_churn
     → Aggregated: fct_churn (max_col_score: 0.61)

4. Fusion:
   → fct_churn: 0.7 * 0.52 + 0.3 * 0.61 = 0.547

5. Output: fct_churn @1 ✓
```

### 4.2 Filter Path: "tabela SOR do dominio comercial"

```
1. Intent Classification:
   → type: DOMAIN_TYPE (confidence: 0.95)
   → detected_table_type: SOR
   → detected_domain: comercial

2. Filter Search:
   → Qdrant filters: {table_type: SOR, business_domain: comercial}
   → Results: 23 tables match filters

3. Table Search:
   → Semantic search with same query

4. Fusion:
   → Tables in BOTH filter + semantic get +0.15 bonus

5. Output: Filtered + ranked tables
```

### 4.3 Conceptual Path: "clientes que estao saindo"

```
1. Intent Classification:
   → type: CONCEPTUAL (confidence: 0.3)

2. Query Expansion (LLM):
   → ["churn de clientes", "tabela de cancelamento",
      "customer attrition", "evasao de clientes"]

3. Multi-Query Search:
   → Search each variation → 4 result sets
   → Count table appearances across all searches

4. Consensus Scoring:
   → fct_churn appears in 4/4 searches → consensus: 1.0
   → fct_churn_02 appears in 2/4 searches → consensus: 0.5

5. Fusion:
   → fct_churn: 0.7 * 0.38 + 0.10 * 1.0 = 0.366

6. Output: fct_churn @1 ✓
```

---

## 5. Implementation Plan

### Phase 1: Query Intent Classifier
- **Files:** `src/catalog_agent/search/intent_classifier.py`
- **Dependencies:** None (rule-based + optional LLM)
- **Acceptance:** Correctly classifies all 48 test queries with >80% accuracy

### Phase 2: Query Expander
- **Files:** `src/catalog_agent/search/query_expander.py`
- **Dependencies:** GeminiClient
- **Acceptance:** Generates 3-5 relevant variations for conceptual queries

### Phase 3: Filter Search
- **Files:** `src/catalog_agent/search/filter_search.py`
- **Dependencies:** VectorStore
- **Acceptance:** Correctly applies Qdrant filters from intent

### Phase 4: Adaptive Fusion Engine
- **Files:** `src/catalog_agent/search/fusion_engine.py`
- **Dependencies:** All search executors
- **Acceptance:** Table-first fusion beats RRF on test dataset

### Phase 5: Strategy Router + Integration
- **Files:** `src/catalog_agent/search/enhanced_search.py`
- **Dependencies:** All above
- **Acceptance:** End-to-end pipeline with 65%+ R@1 on test dataset

### Phase 6: Evaluation
- **Files:** `scripts/evaluate_tier1.py`
- **Acceptance:** Comprehensive comparison vs baseline

---

## 6. Evaluation Criteria

### 6.1 Success Metrics

| Metric | Baseline | Target | Stretch |
|---|---|---|---|
| Overall R@1 | 50.0% | 65.0% | 70.0% |
| Overall R@5 | 58.3% | 75.0% | 80.0% |
| Overall MRR | 0.547 | 0.650 | 0.700 |
| Domain+Type R@1 | 0.0% | 40.0% | 50.0% |
| Conceptual R@1 | 22.2% | 50.0% | 60.0% |
| Column-Based R@1 | 50.0% | 55.0% | 60.0% |
| Entity R@1 | 89.5% | 89.5% | 92.0% |
| P95 Latency | 26ms | 500ms | 300ms |

### 6.2 Test Dataset
- Same 48 queries across 4 difficulty levels
- Same entity-group validation (fair eval)
- Additional: 20 new adversarial queries

### 6.3 Regression Guard
- Entity queries must NOT degrade (maintain 89%+ R@1)
- Latency for simple queries must stay < 100ms

---

## 7. Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| LLM query expansion adds latency | High | Cache expansions, async execution |
| Filter parsing misses edge cases | Medium | Fallback to semantic-only if filter confidence low |
| Fusion weights suboptimal | Medium | Grid search on test dataset |
| Column search adds noise | Medium | Only use column boost when column keywords detected |
| LLM rate limits | High | Use rule-based classifier first, LLM only as fallback |

---

## 8. Future Tiers (Out of Scope)

| Tier | Description | Estimated Impact |
|---|---|---|
| **Tier 2** | Multilingual embedding model | +5-10% R@1 |
| **Tier 2** | LLM reranking of Top-20 | +5-8% R@1 |
| **Tier 2** | Metadata enrichment with real context | +5% R@1 |
| **Tier 3** | Learned fusion weights (ML) | +2-3% R@1 |
| **Tier 3** | Full A-RAG ReAct agent loop | +10-15% R@1 |
