"""Quick test: semantic search against Qdrant."""
from __future__ import annotations
import os, sys
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient

print("Loading model...")
model = SentenceTransformer("all-MiniLM-L6-v2")
client = QdrantClient("http://localhost:6333")

print(f"Tables in Qdrant: {client.get_collection('catalog_tables').points_count}")
print()

while True:
    try:
        query = input("\n> ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nBye!"); break
    if not query:
        continue
    if query.lower() in ("sair", "exit", "quit"):
        print("Bye!"); break

    emb = model.encode(query, normalize_embeddings=True).tolist()

    results = client.query_points(
        collection_name="catalog_tables",
        query=emb,
        limit=5,
    ).points

    print(f"\nTop 5 results for: '{query}'")
    print("-" * 70)
    for i, r in enumerate(results):
        p = r.payload
        print(f"\n{i+1}. {p['table_name']} ({p['database']})")
        print(f"   Type: {p['table_type']} | Domain: {p['business_domain']}")
        print(f"   Quality: {p['quality_pct']}% | Golden: {'Yes' if p['is_golden_source'] else 'No'}")
        print(f"   Update: {p['update_frequency']} | Accesses: {p['access_count']}")
        print(f"   Description: {p['description'][:150]}")
        cols = p.get('columns', [])[:10]
        if cols:
            print(f"   Columns: {', '.join(c['name'] for c in cols)}")
        print(f"   Score: {r.score:.4f}")
