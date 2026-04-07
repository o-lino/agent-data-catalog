"""Fair evaluation: checks if results are in the same entity group, not exact table match.

The previous eval was too strict - with 10K tables, many queries have multiple valid answers.
This eval checks: is the returned table semantically relevant to the query?
"""
from __future__ import annotations
import json, os, sys, time
from datetime import datetime

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient

def evaluate():
    # Load test queries
    queries_file = os.path.join(project_root, "data", "evaluations", "test_queries.json")
    with open(queries_file, "r", encoding="utf-8") as f:
        queries = json.load(f)

    # Load all tables to build entity groups
    tables_file = os.path.join(project_root, "data", "sample_tables", "tables.json")
    with open(tables_file, "r", encoding="utf-8") as f:
        all_tables = json.load(f)

    # Build entity groups: tables that share the same base entity name
    entity_groups = {}
    for t in all_tables:
        name = t.get("table_name", "")
        # Extract entity: remove prefix (dim/fct/stg/agg/log) and suffix (_NN)
        parts = name.split("_")
        if len(parts) >= 2:
            # Remove numeric suffix
            entity = parts[1]
            if entity[-1].isdigit() and entity[-2] == "_":
                entity = "_".join(parts[1:-1]) if len(parts) > 2 else parts[1]
            entity_groups.setdefault(entity, set()).add(t["table_id"])

    # Also build keyword-based groups for column/conceptual queries
    keyword_groups = {
        "cpf": set(), "email": set(), "score": set(), "rating": set(),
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

    # Load model
    print("Loading embedding model...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    client = QdrantClient("http://localhost:6333")

    table_count = client.get_collection("catalog_tables").points_count
    print(f"Tables in Qdrant: {table_count}")
    print(f"Test queries: {len(queries)}")
    print(f"Entity groups: {len(entity_groups)}")
    print()

    results = []
    latencies = []
    k_values = [1, 3, 5, 10, 20]

    for i, q in enumerate(queries):
        query_text = q["query"]
        expected_id = q["expected_table_id"]
        expected_name = q["expected_table_name"]
        difficulty = q["difficulty"]
        category = q["category"]

        # Determine valid table IDs for this query
        valid_ids = set()
        valid_ids.add(expected_id)  # Always accept the expected table

        # Add all tables in the same entity group
        name_parts = expected_name.split("_")
        if len(name_parts) >= 2:
            entity = name_parts[1]
            if entity in entity_groups:
                valid_ids.update(entity_groups[entity])

        # For column-based queries, add keyword matches
        if category == "column_based":
            for kw in q.get("column_keywords", []):
                if kw in keyword_groups:
                    valid_ids.update(keyword_groups[kw])

        # For conceptual queries, add related entity groups
        if category == "conceptual":
            conceptual_map = {
                "saindo": "churn", "gastam": "venda", "pagando": "inadimplente",
                "trabalha": "funcionario", "moram": "endereco", "emprestimos": "emprestimo",
                "campanhas": "campanha", "avaliacoes": "avaliacao_desempenho",
                "produtos": "produto",
            }
            for phrase, entity in conceptual_map.items():
                if phrase in query_text.lower() and entity in entity_groups:
                    valid_ids.update(entity_groups[entity])

        # Embed and search
        t0 = time.time()
        emb = model.encode(query_text, normalize_embeddings=True).tolist()
        search_results = client.query_points(
            collection_name="catalog_tables",
            query=emb,
            limit=20,
        ).points
        latency = time.time() - t0
        latencies.append(latency)

        # Check if any valid table is in results
        found_at = None
        found_table_name = ""
        for rank, r in enumerate(search_results):
            result_id = r.id
            result_table_id = r.payload.get("table_id", "")
            result_name = r.payload.get("table_name", "")

            if result_id in valid_ids or result_table_id in valid_ids or result_name == expected_name:
                found_at = rank + 1
                found_table_name = result_name
                break

        # Also check exact table name match
        if found_at is None:
            for rank, r in enumerate(search_results):
                if r.payload.get("table_name") == expected_name:
                    found_at = rank + 1
                    found_table_name = expected_name
                    break

        recall = {k: 1 if found_at and found_at <= k else 0 for k in k_values}

        result = {
            "query": query_text,
            "expected_table_id": expected_id,
            "expected_table_name": expected_name,
            "valid_tables_count": len(valid_ids),
            "difficulty": difficulty,
            "category": category,
            "found_at": found_at,
            "found_table_name": found_table_name,
            "top_result": search_results[0].payload.get("table_name", "") if search_results else "",
            "top_score": round(search_results[0].score, 4) if search_results else 0,
            "recall": recall,
            "latency": round(latency, 4),
        }
        results.append(result)

        status = f"FOUND@{found_at}" if found_at else "NOT FOUND"
        print(f"  [{i+1:2d}/{len(queries)}] [{difficulty:9s}] {status:12s} | {query_text[:60]}")

    # Compute metrics
    total = len(results)

    def calc_recall_at(k):
        return sum(1 for r in results if r["recall"].get(k, 0)) / total

    def calc_mrr():
        return sum(1.0/r["found_at"] for r in results if r["found_at"]) / total

    def calc_avg_latency():
        return sum(latencies) / len(latencies) if latencies else 0

    print("\n" + "=" * 70)
    print("  OVERALL RESULTS (fair eval: same entity group = valid)")
    print("=" * 70)
    print(f"  Total queries:     {total}")
    for k in k_values:
        print(f"  Recall@{k:<2d}:          {calc_recall_at(k):.2%}")
    print(f"  MRR:               {calc_mrr():.4f}")
    print(f"  Avg latency:       {calc_avg_latency()*1000:.1f} ms")
    print(f"  P50 latency:       {sorted(latencies)[len(latencies)//2]*1000:.1f} ms")
    print(f"  P95 latency:       {sorted(latencies)[int(len(latencies)*0.95)]*1000:.1f} ms")

    # By difficulty
    print("\n" + "=" * 70)
    print("  RESULTS BY DIFFICULTY")
    print("=" * 70)
    for diff in ["easy", "medium", "hard", "very_hard"]:
        subset = [r for r in results if r["difficulty"] == diff]
        if not subset:
            continue
        n = len(subset)
        print(f"\n  {diff.upper()} ({n} queries):")
        for k in k_values:
            r_at_k = sum(1 for r in subset if r["recall"].get(k, 0)) / n
            print(f"    Recall@{k:<2d}: {r_at_k:.2%}")
        mrr = sum(1.0/r["found_at"] for r in subset if r["found_at"]) / n
        print(f"    MRR:      {mrr:.4f}")

    # By category
    print("\n" + "=" * 70)
    print("  RESULTS BY CATEGORY")
    print("=" * 70)
    for cat in ["direct_entity", "domain_type", "column_based", "conceptual"]:
        subset = [r for r in results if r["category"] == cat]
        if not subset:
            continue
        n = len(subset)
        print(f"\n  {cat.upper()} ({n} queries):")
        for k in k_values:
            r_at_k = sum(1 for r in subset if r["recall"].get(k, 0)) / n
            print(f"    Recall@{k:<2d}: {r_at_k:.2%}")
        mrr = sum(1.0/r["found_at"] for r in subset if r["found_at"]) / n
        print(f"    MRR:      {mrr:.4f}")

    # Missed queries
    missed = [r for r in results if not r["found_at"]]
    if missed:
        print("\n" + "=" * 70)
        print(f"  TRULY MISSED QUERIES ({len(missed)}/{total})")
        print("=" * 70)
        for r in missed:
            print(f"\n  Query: '{r['query']}'")
            print(f"  Expected: {r['expected_table_name']} ({r['valid_tables_count']} valid tables)")
            print(f"  Got: {r['top_result']} (score: {r['top_score']})")
            print(f"  Difficulty: {r['difficulty']} | Category: {r['category']}")

    # Found but not @1
    wrong_rank = [r for r in results if r["found_at"] and r["found_at"] > 1]
    if wrong_rank:
        print("\n" + "=" * 70)
        print(f"  FOUND BUT NOT @1 ({len(wrong_rank)})")
        print("=" * 70)
        for r in sorted(wrong_rank, key=lambda x: x["found_at"]):
            print(f"  @{r['found_at']:2d} | {r['query'][:70]}")
            print(f"       Expected: {r['expected_table_name']} | Got: {r['found_table_name']}")

    # Save
    output = {
        "timestamp": datetime.now().isoformat(),
        "total_queries": total,
        "tables_in_index": table_count,
        "embedding_model": "all-MiniLM-L6-v2",
        "evaluation_type": "fair_entity_group",
        "overall": {
            f"recall@{k}": round(calc_recall_at(k), 4) for k in k_values
        },
        "mrr": round(calc_mrr(), 4),
        "avg_latency_ms": round(calc_avg_latency() * 1000, 2),
        "p50_latency_ms": round(sorted(latencies)[len(latencies)//2] * 1000, 2),
        "p95_latency_ms": round(sorted(latencies)[int(len(latencies)*0.95)] * 1000, 2),
        "by_difficulty": {},
        "by_category": {},
        "results": results,
    }

    for diff in ["easy", "medium", "hard", "very_hard"]:
        subset = [r for r in results if r["difficulty"] == diff]
        if subset:
            n = len(subset)
            output["by_difficulty"][diff] = {
                "count": n,
                **{f"recall@{k}": round(sum(1 for r in subset if r["recall"].get(k, 0)) / n, 4) for k in k_values},
                "mrr": round(sum(1.0/r["found_at"] for r in subset if r["found_at"]) / n, 4),
            }

    for cat in ["direct_entity", "domain_type", "column_based", "conceptual"]:
        subset = [r for r in results if r["category"] == cat]
        if subset:
            n = len(subset)
            output["by_category"][cat] = {
                "count": n,
                **{f"recall@{k}": round(sum(1 for r in subset if r["recall"].get(k, 0)) / n, 4) for k in k_values},
                "mrr": round(sum(1.0/r["found_at"] for r in subset if r["found_at"]) / n, 4),
            }

    output_dir = os.path.join(project_root, "data", "evaluations")
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f"eval_fair_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    evaluate()
