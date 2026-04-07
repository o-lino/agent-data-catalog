"""Comprehensive evaluation of the Data Catalog Agent search.

Tests semantic search against Qdrant with queries across 4 difficulty levels.
Reports Recall@K, MRR, latency, and per-category breakdowns.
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

    # Load model
    print("Loading embedding model...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    client = QdrantClient("http://localhost:6333")

    table_count = client.get_collection("catalog_tables").points_count
    print(f"Tables in Qdrant: {table_count}")
    print(f"Test queries: {len(queries)}")
    print()

    # Run evaluation
    results = []
    latencies = []
    k_values = [1, 3, 5, 10, 20]

    for i, q in enumerate(queries):
        query_text = q["query"]
        expected_id = q["expected_table_id"]
        expected_name = q["expected_table_name"]
        difficulty = q["difficulty"]
        category = q["category"]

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

        # Check recall@k
        found_at = None
        for rank, r in enumerate(search_results):
            if r.id == expected_id or r.payload.get("table_id") == expected_id:
                found_at = rank + 1
                break

        # Also check by table name
        if found_at is None:
            for rank, r in enumerate(search_results):
                if r.payload.get("table_name") == expected_name:
                    found_at = rank + 1
                    break

        recall = {k: 1 if found_at and found_at <= k else 0 for k in k_values}

        result = {
            "query": query_text,
            "expected_table_id": expected_id,
            "expected_table_name": expected_name,
            "difficulty": difficulty,
            "category": category,
            "found_at": found_at,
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
        rr_sum = 0
        for r in results:
            if r["found_at"]:
                rr_sum += 1.0 / r["found_at"]
        return rr_sum / total

    def calc_avg_latency():
        return sum(latencies) / len(latencies) if latencies else 0

    print("\n" + "=" * 70)
    print("  OVERALL RESULTS")
    print("=" * 70)
    print(f"  Total queries:     {total}")
    for k in k_values:
        print(f"  Recall@{k:<2d}:          {calc_recall_at(k):.2%}")
    print(f"  MRR:               {calc_mrr():.4f}")
    print(f"  Avg latency:       {calc_avg_latency()*1000:.1f} ms")
    print(f"  Min latency:       {min(latencies)*1000:.1f} ms")
    print(f"  Max latency:       {max(latencies)*1000:.1f} ms")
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
        avg_lat = sum(r["latency"] for r in subset) / n
        print(f"    Avg lat:  {avg_lat*1000:.1f} ms")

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
        print(f"  MISSED QUERIES ({len(missed)}/{total})")
        print("=" * 70)
        for r in missed:
            print(f"\n  Query: '{r['query']}'")
            print(f"  Expected: {r['expected_table_name']} ({r['expected_table_id']})")
            print(f"  Got: {r['top_result']} (score: {r['top_score']})")
            print(f"  Difficulty: {r['difficulty']} | Category: {r['category']}")

    # Found but wrong rank
    wrong_rank = [r for r in results if r["found_at"] and r["found_at"] > 1]
    if wrong_rank:
        print("\n" + "=" * 70)
        print(f"  FOUND BUT NOT @1 ({len(wrong_rank)})")
        print("=" * 70)
        for r in sorted(wrong_rank, key=lambda x: x["found_at"]):
            print(f"  @{r['found_at']:2d} | {r['query'][:70]}")
            print(f"       Expected: {r['expected_table_name']} | Got: {r['top_result']}")

    # Save results
    output = {
        "timestamp": datetime.now().isoformat(),
        "total_queries": total,
        "tables_in_index": table_count,
        "embedding_model": "all-MiniLM-L6-v2",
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
    output_file = os.path.join(output_dir, f"eval_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    evaluate()
