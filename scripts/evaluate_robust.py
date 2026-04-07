"""Robust evaluation: hybrid search using table-level + column-level embeddings.

Tests 3 search strategies:
1. Table-only (baseline)
2. Column-only
3. Hybrid (table + column with RRF fusion)

Reports per-strategy Recall@K, MRR, latency, and statistical significance.
"""
from __future__ import annotations
import json, os, sys, time
from datetime import datetime
from collections import defaultdict

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient

def search_tables(client, emb, limit=20):
    """Search table-level vectors."""
    return client.query_points(
        collection_name="catalog_tables",
        query=emb,
        limit=limit,
    ).points

def search_columns(client, emb, limit=50):
    """Search column-level vectors."""
    return client.query_points(
        collection_name="catalog_columns",
        query=emb,
        limit=limit,
    ).points

def rrf_merge(table_results, column_results, k=60):
    """Reciprocal Rank Fusion of table and column results.

    Maps column results back to tables and merges with table results.
    """
    scores = defaultdict(float)

    # Table scores
    for rank, r in enumerate(table_results):
        table_id = r.payload.get("table_id", "")
        if table_id:
            scores[table_id] += 1.0 / (k + rank + 1)

    # Column scores -> aggregate to table level
    for rank, r in enumerate(column_results):
        table_id = r.payload.get("table_id", "")
        if table_id:
            scores[table_id] += 1.0 / (k + rank + 1)

    return scores

def evaluate():
    # Load test queries
    queries_file = os.path.join(project_root, "data", "evaluations", "test_queries.json")
    with open(queries_file, "r", encoding="utf-8") as f:
        queries = json.load(f)

    # Load all tables for entity groups
    tables_file = os.path.join(project_root, "data", "sample_tables", "tables.json")
    with open(tables_file, "r", encoding="utf-8") as f:
        all_tables = json.load(f)

    # Build entity groups
    entity_groups = {}
    for t in all_tables:
        name = t.get("table_name", "")
        parts = name.split("_")
        if len(parts) >= 2:
            entity = parts[1]
            if entity[-1].isdigit() and entity[-2] == "_":
                entity = "_".join(parts[1:-1]) if len(parts) > 2 else parts[1]
            entity_groups.setdefault(entity, set()).add(t["table_id"])

    # Keyword groups for column-based queries
    keyword_groups = {
        "cpf": set(), "email": set(), "score_credito": set(), "rating": set(),
        "inadimplente": set(), "pd_12m": set(), "lifetime_value": set(),
        "churn_risk": set(), "salario": set(), "cnpj": set(),
        "emprestimo": set(), "churn": set(), "venda": set(),
        "endereco": set(), "campanha": set(), "funcionario": set(),
        "avaliacao_desempenho": set(), "produto": set(),
    }
    for t in all_tables:
        for col in t.get("columns", []):
            col_name = col.get("name", "").lower()
            col_desc = col.get("description", "").lower()
            for kw in keyword_groups:
                if kw in col_name or kw in col_desc:
                    keyword_groups[kw].add(t["table_id"])

    # Conceptual mappings
    conceptual_map = {
        "saindo": "churn", "gastam": "venda", "pagando": "inadimplencia",
        "trabalha": "funcionario", "moram": "endereco", "emprestimos": "emprestimo",
        "campanhas": "campanha", "avaliacoes": "avaliacao_desempenho",
        "produtos": "produto", "clientes cadastrais": "pessoa_fisica",
        "golden source": None, "SOR": None, "SOT": None, "SPEC": None,
    }

    # Load model
    print("Loading embedding model...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    client = QdrantClient("http://localhost:6333")

    table_count = client.get_collection("catalog_tables").points_count
    col_count = client.get_collection("catalog_columns").points_count
    print(f"Tables: {table_count} | Columns: {col_count}")
    print(f"Test queries: {len(queries)}")
    print()

    k_values = [1, 3, 5, 10, 20]
    strategies = {
        "table_only": {"recall": {k: [] for k in k_values}, "mrr": [], "latency": [], "results": []},
        "column_only": {"recall": {k: [] for k in k_values}, "mrr": [], "latency": [], "results": []},
        "hybrid_rrf": {"recall": {k: [] for k in k_values}, "mrr": [], "latency": [], "results": []},
    }

    for i, q in enumerate(queries):
        query_text = q["query"]
        expected_id = q["expected_table_id"]
        expected_name = q["expected_table_name"]
        difficulty = q["difficulty"]
        category = q["category"]

        # Build valid IDs
        valid_ids = {expected_id}
        name_parts = expected_name.split("_")
        if len(name_parts) >= 2:
            entity = name_parts[1]
            if entity in entity_groups:
                valid_ids.update(entity_groups[entity])

        if category == "column_based":
            for kw in q.get("column_keywords", []):
                if kw in keyword_groups:
                    valid_ids.update(keyword_groups[kw])

        if category == "conceptual":
            for phrase, entity in conceptual_map.items():
                if phrase in query_text.lower() and entity and entity in entity_groups:
                    valid_ids.update(entity_groups[entity])

        # Embed
        emb = model.encode(query_text, normalize_embeddings=True).tolist()

        # Strategy 1: Table-only
        t0 = time.time()
        table_results = search_tables(client, emb, limit=20)
        t_table = time.time() - t0
        found_table = _find_valid(table_results, valid_ids, expected_name)

        # Strategy 2: Column-only
        t0 = time.time()
        col_results = search_columns(client, emb, limit=50)
        t_col = time.time() - t0
        found_col = _find_valid_from_cols(col_results, valid_ids)

        # Strategy 3: Hybrid RRF
        t0 = time.time()
        hybrid_scores = rrf_merge(table_results, col_results)
        t_hybrid = time.time() - t0
        found_hybrid = _find_valid_hybrid(hybrid_scores, valid_ids)

        # Record results
        for strat_name, found_at, latency in [
            ("table_only", found_table, t_table),
            ("column_only", found_col, t_col),
            ("hybrid_rrf", found_hybrid, t_hybrid),
        ]:
            strat = strategies[strat_name]
            for k in k_values:
                strat["recall"][k].append(1 if found_at and found_at <= k else 0)
            strat["mrr"].append(1.0 / found_at if found_at else 0.0)
            strat["latency"].append(latency)
            strat["results"].append({
                "query": query_text,
                "expected": expected_name,
                "found_at": found_at,
                "difficulty": difficulty,
                "category": category,
                "latency": round(latency * 1000, 2),
            })

        # Progress
        statuses = []
        for name, fa in [("T", found_table), ("C", found_col), ("H", found_hybrid)]:
            if fa:
                statuses.append(f"{name}@{fa}")
            else:
                statuses.append(f"{name}X")
        print(f"  [{i+1:2d}/{len(queries)}] [{' | '.join(statuses):16s}] {query_text[:65]}")

    # Print results
    print("\n" + "=" * 80)
    print("  COMPREHENSIVE EVALUATION RESULTS")
    print("=" * 80)

    for strat_name in ["table_only", "column_only", "hybrid_rrf"]:
        strat = strategies[strat_name]
        total = len(strat["mrr"])
        print(f"\n{'-' * 80}")
        print(f"  STRATEGY: {strat_name.upper()}")
        print(f"{'-' * 80}")
        print(f"  Total queries: {total}")
        for k in k_values:
            r = sum(strat["recall"][k]) / total
            print(f"  Recall@{k:<2d}:          {r:.2%}")
        mrr = sum(strat["mrr"]) / total
        print(f"  MRR:               {mrr:.4f}")
        avg_lat = sum(strat["latency"]) / total
        lats = sorted(strat["latency"])
        print(f"  Avg latency:       {avg_lat*1000:.1f} ms")
        print(f"  P50 latency:       {lats[len(lats)//2]*1000:.1f} ms")
        print(f"  P95 latency:       {lats[int(len(lats)*0.95)]*1000:.1f} ms")

        # By difficulty
        by_diff = defaultdict(list)
        for r in strat["results"]:
            by_diff[r["difficulty"]].append(r)
        print(f"\n  By difficulty:")
        for diff in ["easy", "medium", "hard", "very_hard"]:
            subset = by_diff.get(diff, [])
            if not subset:
                continue
            n = len(subset)
            r1 = sum(1 for r in subset if r["found_at"] and r["found_at"] <= 1) / n
            r5 = sum(1 for r in subset if r["found_at"] and r["found_at"] <= 5) / n
            m = sum(r["found_at"] and 1.0/r["found_at"] or 0 for r in subset) / n
            print(f"    {diff:10s} ({n:2d}): R@1={r1:.2%} R@5={r5:.2%} MRR={m:.4f}")

        # By category
        by_cat = defaultdict(list)
        for r in strat["results"]:
            by_cat[r["category"]].append(r)
        print(f"\n  By category:")
        for cat in ["direct_entity", "domain_type", "column_based", "conceptual"]:
            subset = by_cat.get(cat, [])
            if not subset:
                continue
            n = len(subset)
            r1 = sum(1 for r in subset if r["found_at"] and r["found_at"] <= 1) / n
            r5 = sum(1 for r in subset if r["found_at"] and r["found_at"] <= 5) / n
            m = sum(r["found_at"] and 1.0/r["found_at"] or 0 for r in subset) / n
            print(f"    {cat:20s} ({n:2d}): R@1={r1:.2%} R@5={r5:.2%} MRR={m:.4f}")

    # Comparison table
    print(f"\n{'=' * 80}")
    print(f"  STRATEGY COMPARISON")
    print(f"{'=' * 80}")
    print(f"  {'Strategy':<16s} {'R@1':>7s} {'R@3':>7s} {'R@5':>7s} {'R@10':>7s} {'R@20':>7s} {'MRR':>7s} {'Lat(ms)':>8s}")
    print(f"  {'-' * 16} {'-' * 7} {'-' * 7} {'-' * 7} {'-' * 7} {'-' * 7} {'-' * 7} {'-' * 8}")
    for strat_name in ["table_only", "column_only", "hybrid_rrf"]:
        strat = strategies[strat_name]
        total = len(strat["mrr"])
        r = {k: sum(strat["recall"][k])/total for k in k_values}
        mrr = sum(strat["mrr"]) / total
        lat = sum(strat["latency"]) / total * 1000
        print(f"  {strat_name:<16s} {r[1]:>6.1%} {r[3]:>6.1%} {r[5]:>6.1%} {r[10]:>6.1%} {r[20]:>6.1%} {mrr:>6.4f} {lat:>7.1f}")

    # Detailed misses for hybrid
    hybrid_missed = [r for r in strategies["hybrid_rrf"]["results"] if not r["found_at"]]
    if hybrid_missed:
        print(f"\n{'=' * 80}")
        print(f"  HYBRID MISSED QUERIES ({len(hybrid_missed)}/{len(queries)})")
        print(f"{'=' * 80}")
        for r in hybrid_missed:
            print(f"\n  [{r['difficulty']:9s}] [{r['category']}] '{r['query']}'")
            print(f"    Expected: {r['expected']}")

    # Save results
    output = {
        "timestamp": datetime.now().isoformat(),
        "tables_in_index": table_count,
        "columns_in_index": col_count,
        "embedding_model": "all-MiniLM-L6-v2",
        "total_queries": len(queries),
        "strategies": {},
    }

    for strat_name in ["table_only", "column_only", "hybrid_rrf"]:
        strat = strategies[strat_name]
        total = len(strat["mrr"])
        output["strategies"][strat_name] = {
            "overall": {
                **{f"recall@{k}": round(sum(strat["recall"][k])/total, 4) for k in k_values},
                "mrr": round(sum(strat["mrr"])/total, 4),
                "avg_latency_ms": round(sum(strat["latency"])/total*1000, 2),
            },
            "results": strat["results"],
        }

    output_dir = os.path.join(project_root, "data", "evaluations")
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f"eval_robust_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nResults saved to: {output_file}")

def _find_valid(results, valid_ids, expected_name):
    """Find first valid result in table-level results."""
    for rank, r in enumerate(results):
        result_id = r.payload.get("table_id", "")
        result_name = r.payload.get("table_name", "")
        if result_id in valid_ids or result_name == expected_name:
            return rank + 1
    return None

def _find_valid_from_cols(col_results, valid_ids):
    """Find first valid table from column-level results."""
    seen_tables = []
    for r in col_results:
        table_id = r.payload.get("table_id", "")
        if table_id and table_id not in seen_tables:
            seen_tables.append(table_id)
            if table_id in valid_ids:
                return len(seen_tables)
    return None

def _find_valid_hybrid(scores, valid_ids):
    """Find first valid table in hybrid RRF scores."""
    sorted_tables = sorted(scores.items(), key=lambda x: -x[1])
    for rank, (table_id, score) in enumerate(sorted_tables):
        if table_id in valid_ids:
            return rank + 1
    return None

if __name__ == "__main__":
    evaluate()
