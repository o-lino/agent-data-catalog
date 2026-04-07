"""Evaluate Tier 1 Enhanced Search Pipeline."""
from __future__ import annotations
import json, os, sys, time
from datetime import datetime

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from catalog_agent.search.enhanced_search import EnhancedSearch

def evaluate():
    queries_file = os.path.join(project_root, "data", "evaluations", "test_queries.json")
    with open(queries_file, "r", encoding="utf-8") as f:
        queries = json.load(f)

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

    keyword_groups = {
        "cpf": set(), "email": set(), "score_credito": set(), "rating": set(),
        "inadimplente": set(), "pd_12m": set(), "lifetime_value": set(),
        "churn_risk": set(), "salario": set(), "cnpj": set(),
    }
    for t in all_tables:
        for col in t.get("columns", []):
            col_name = col.get("name", "").lower()
            col_desc = col.get("description", "").lower()
            for kw in keyword_groups:
                if kw in col_name or kw in col_desc:
                    keyword_groups[kw].add(t["table_id"])

    conceptual_map = {
        "saindo": "churn", "gastam": "venda", "pagando": "inadimplencia",
        "trabalha": "funcionario", "moram": "endereco", "emprestimos": "emprestimo",
        "campanhas": "campanha", "avaliacoes": "avaliacao_desempenho",
        "produtos": "produto", "clientes cadastrais": "pessoa_fisica",
    }

    from catalog_agent.core.llm import GeminiClient
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    llm_client = GeminiClient(api_key=api_key) if api_key else None

    print(f"Initializing Enhanced Search (multilingual) with LLM: {llm_client is not None}...")
    search = EnhancedSearch(embedding_model="multilingual", llm_client=llm_client)

    k_values = [1, 3, 5, 10, 20]
    results = []
    latencies = []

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

        # Execute search
        t0 = time.time()
        response = search.search(query_text, limit=20)
        latency = time.time() - t0
        latencies.append(latency)

        # Check recall
        found_at = None
        for rank, r in enumerate(response["results"]):
            if r["table_id"] in valid_ids or r.get("table_name") == expected_name:
                found_at = rank + 1
                break

        recall = {k: 1 if found_at and found_at <= k else 0 for k in k_values}
        results.append({
            "query": query_text,
            "expected_table_id": expected_id,
            "expected_table_name": expected_name,
            "difficulty": difficulty,
            "category": category,
            "intent_type": response["intent"]["type"],
            "found_at": found_at,
            "top_result": response["results"][0]["table_name"] if response["results"] else "",
            "top_score": response["results"][0]["score"] if response["results"] else 0,
            "recall": recall,
            "latency": round(latency, 4),
        })

        status = f"FOUND@{found_at}" if found_at else "NOT FOUND"
        print(f"  [{i+1:2d}/{len(queries)}] [{difficulty:9s}] [{response['intent']['type']:12s}] {status:12s} | {query_text[:60]}")

    # Metrics
    total = len(results)
    def calc_recall_at(k):
        return sum(1 for r in results if r["recall"].get(k, 0)) / total
    def calc_mrr():
        return sum(1.0/r["found_at"] for r in results if r["found_at"]) / total

    print("\n" + "=" * 70)
    print("  TIER 1 ENHANCED SEARCH RESULTS")
    print("=" * 70)
    print(f"  Total queries:     {total}")
    for k in k_values:
        print(f"  Recall@{k:<2d}:          {calc_recall_at(k):.2%}")
    print(f"  MRR:               {calc_mrr():.4f}")
    print(f"  Avg latency:       {sum(latencies)/len(latencies)*1000:.1f} ms")
    print(f"  P50 latency:       {sorted(latencies)[len(latencies)//2]*1000:.1f} ms")
    print(f"  P95 latency:       {sorted(latencies)[int(len(latencies)*0.95)]*1000:.1f} ms")

    # By difficulty
    print("\n  BY DIFFICULTY:")
    for diff in ["easy", "medium", "hard", "very_hard"]:
        subset = [r for r in results if r["difficulty"] == diff]
        if not subset: continue
        n = len(subset)
        r1 = sum(1 for r in subset if r["recall"].get(1, 0)) / n
        r5 = sum(1 for r in subset if r["recall"].get(5, 0)) / n
        mrr = sum(1.0/r["found_at"] for r in subset if r["found_at"]) / n
        print(f"    {diff:10s} ({n:2d}): R@1={r1:.2%} R@5={r5:.2%} MRR={mrr:.4f}")

    # By category
    print("\n  BY CATEGORY:")
    for cat in ["direct_entity", "domain_type", "column_based", "conceptual"]:
        subset = [r for r in results if r["category"] == cat]
        if not subset: continue
        n = len(subset)
        r1 = sum(1 for r in subset if r["recall"].get(1, 0)) / n
        r5 = sum(1 for r in subset if r["recall"].get(5, 0)) / n
        mrr = sum(1.0/r["found_at"] for r in subset if r["found_at"]) / n
        print(f"    {cat:20s} ({n:2d}): R@1={r1:.2%} R@5={r5:.2%} MRR={mrr:.4f}")

    # Missed
    missed = [r for r in results if not r["found_at"]]
    if missed:
        print(f"\n  MISSED ({len(missed)}/{total}):")
        for r in missed:
            print(f"    [{r['intent_type']:12s}] {r['query'][:70]}")
            print(f"      Expected: {r['expected_table_name']} | Got: {r['top_result']}")

    # Save
    output = {
        "timestamp": datetime.now().isoformat(),
        "pipeline": "tier1_enhanced",
        "total_queries": total,
        "overall": {
            **{f"recall@{k}": round(calc_recall_at(k), 4) for k in k_values},
            "mrr": round(calc_mrr(), 4),
            "avg_latency_ms": round(sum(latencies)/len(latencies)*1000, 2),
        },
        "results": results,
    }
    output_dir = os.path.join(project_root, "data", "evaluations")
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f"eval_tier1_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    evaluate()
