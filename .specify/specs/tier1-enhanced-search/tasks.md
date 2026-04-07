# Tier 1 Implementation Tasks

## Phase 1: Query Intent Classifier
**File:** `src/catalog_agent/search/intent_classifier.py`

### Task 1.1: Define QueryIntent dataclass
- QueryType enum: ENTITY, DOMAIN_TYPE, COLUMN, CONCEPTUAL
- QueryIntent dataclass with all fields

### Task 1.2: Rule-based classifier
- Domain detection: comercial, financeiro, risco, cadastro, operacional, rh
- Table type detection: SOR, SOT, SPEC
- Golden source detection: "golden source"
- Quality detection: "qualidade acima de X%", "qualidade maior que X"
- Update frequency detection: D-0, D-1, D-2, etc
- Column keyword detection: "coluna", "campo", "tem coluna de"
- Entity keyword extraction

### Task 1.3: Confidence scoring
- High confidence (>0.8): Clear patterns matched
- Medium confidence (0.5-0.8): Some patterns matched
- Low confidence (<0.5): Vague query, needs LLM fallback

### Task 1.4: LLM fallback classifier
- Prompt for intent classification
- Parse JSON response
- Merge with rule-based results

### Acceptance Criteria
- Classifies all 48 test queries with >80% accuracy
- No false positives on entity detection
- Latency < 10ms for rule-based, < 500ms for LLM fallback

---

## Phase 2: Query Expander
**File:** `src/catalog_agent/search/query_expander.py`

### Task 2.1: LLM-based query expansion
- Prompt for generating 3-5 variations
- Parse JSON array response
- Filter duplicates and empty strings

### Task 2.2: Consensus scoring
- Track which tables appear in which variation results
- Calculate consensus_score = appearances / total_variations

### Acceptance Criteria
- Generates 3-5 relevant variations for conceptual queries
- Consensus scoring correctly identifies tables appearing in multiple results
- Latency < 2s per expansion

---

## Phase 3: Filter Search
**File:** `src/catalog_agent/search/filter_search.py`

### Task 3.1: Build Qdrant filters from intent
- Map intent fields to Qdrant filter conditions
- Support: business_domain, table_type, is_golden_source, min_quality, update_frequency

### Task 3.2: Filtered semantic search
- Apply filters to Qdrant query
- Return filtered results with scores

### Task 3.3: Filter match bonus
- Tables matching all filters get +0.15 bonus
- Tables matching partial filters get +0.05 bonus

### Acceptance Criteria
- Correctly applies all filter types
- Returns results in < 50ms
- Filter match bonus correctly applied

---

## Phase 4: Adaptive Fusion Engine
**File:** `src/catalog_agent/search/fusion_engine.py`

### Task 4.1: Table-first fusion
- Combine table scores and column scores
- Formula: 0.7 * table_score + 0.3 * column_score
- Handle missing scores gracefully

### Task 4.2: Filter bonus integration
- Add filter match bonus to fusion
- Tables in filter results get +0.15

### Task 4.3: Consensus bonus integration
- Add consensus bonus to fusion
- Tables with high consensus get +0.10 * consensus_score

### Task 4.4: Result ranking
- Sort by final score descending
- Include score breakdown in results

### Acceptance Criteria
- Beats RRF baseline on test dataset
- Table-first fusion maintains entity query performance (89%+ R@1)
- Improves column-based query performance (50% → 55%+ R@1)

---

## Phase 5: Strategy Router + Integration
**File:** `src/catalog_agent/search/enhanced_search.py`

### Task 5.1: Strategy router
- Select search strategies based on intent type
- ENTITY: Table + Column
- DOMAIN_TYPE: Filter + Table
- COLUMN: Column + Table
- CONCEPTUAL: Query Expansion → Multi-Query → Consensus
- Unknown: All strategies

### Task 5.2: End-to-end pipeline
- Wire all components together
- Handle errors gracefully
- Log execution details

### Task 5.3: CLI integration
- Update quick_test.py to use enhanced search
- Add intent display to output

### Acceptance Criteria
- End-to-end pipeline with 65%+ R@1 on test dataset
- No regression on entity queries (89%+ R@1)
- Latency < 500ms for simple queries

---

## Phase 6: Evaluation
**File:** `scripts/evaluate_tier1.py`

### Task 6.1: Baseline comparison
- Run same 48 queries through baseline and enhanced pipeline
- Compare R@1, R@3, R@5, R@10, R@20, MRR

### Task 6.2: Per-category breakdown
- Entity, Domain+Type, Column-Based, Conceptual
- Show improvement per category

### Task 6.3: Latency analysis
- P50, P95, P99 latency
- Compare baseline vs enhanced

### Task 6.4: Regression guard
- Verify entity queries don't degrade
- Verify latency stays within bounds

### Acceptance Criteria
- Comprehensive evaluation report
- All metrics meet or exceed targets
- No regressions detected
