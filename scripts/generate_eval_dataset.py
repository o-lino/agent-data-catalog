"""Generate evaluation dataset with known queries and expected tables.

Creates queries that should match specific tables in our 10K catalog.
Each query has a ground truth table_id and difficulty level.
"""
from __future__ import annotations
import json, os, random, sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

random.seed(42)

# Load all tables to pick ground truths
tables_file = os.path.join(project_root, "data", "sample_tables", "tables.json")
with open(tables_file, "r", encoding="utf-8") as f:
    all_tables = json.load(f)

# Index tables by characteristics
by_domain = {}
by_type = {}
by_quality_range = {"high": [], "medium": [], "low": []}
golden = []
by_entity = {}

for t in all_tables:
    d = t.get("business_domain", "")
    by_domain.setdefault(d, []).append(t)
    
    tt = t.get("table_type", "")
    by_type.setdefault(tt, []).append(t)
    
    q = t.get("quality_pct", 0)
    if q >= 90:
        by_quality_range["high"].append(t)
    elif q >= 70:
        by_quality_range["medium"].append(t)
    else:
        by_quality_range["low"].append(t)
    
    if t.get("is_golden_source"):
        golden.append(t)
    
    # Group by entity (from table_name prefix)
    name = t.get("table_name", "")
    parts = name.split("_")
    if len(parts) >= 2:
        entity = "_".join(parts[1:])  # e.g., "cliente" from "dim_cliente"
        by_entity.setdefault(entity, []).append(t)

# Build evaluation queries
queries = []

# === EASY: Direct entity match ===
easy_queries = [
    ("tabela de churn de clientes", "churn"),
    ("dados de transacoes financeiras", "transacao"),
    ("tabela de emprestimos", "emprestimo"),
    ("dados de clientes cadastrais", "pessoa_fisica"),
    ("tabela de funcionarios", "funcionario"),
    ("dados de campanhas de marketing", "campanha"),
    ("tabela de produtos", "produto"),
    ("dados de vendas", "venda"),
    ("tabela de contas bancarias", "conta"),
    ("dados de score de credito", "score_credito"),
    ("tabela de inadimplencia", "inadimplencia"),
    ("dados de garantias", "garantia"),
    ("tabela de folha de pagamento", "folha_pagamento"),
    ("dados de endereco de clientes", "endereco"),
    ("tabela de pessoa juridica", "pessoa_juridica"),
    ("dados de log de acessos", "log_acesso"),
    ("tabela de eventos do sistema", "evento_sistema"),
    ("dados de avaliacoes de desempenho", "avaliacao_desempenho"),
    ("tabela de beneficios", "beneficio"),
    ("dados de carteiras de investimento", "carteira"),
]

for query_text, entity in easy_queries:
    candidates = by_entity.get(entity, [])
    if candidates:
        target = random.choice(candidates)
        queries.append({
            "query": query_text,
            "expected_table_id": target["table_id"],
            "expected_table_name": target["table_name"],
            "domain": target.get("business_domain", ""),
            "difficulty": "easy",
            "category": "direct_entity",
        })

# === MEDIUM: Domain + type queries ===
medium_queries = [
    ("tabela SOR do dominio comercial", "comercial", "SOR"),
    ("tabela golden source do dominio financeiro", "financeiro", None),
    ("tabela SPEC do dominio de risco", "risco", "SPEC"),
    ("tabela do dominio cadastro com alta qualidade", "cadastro", None),
    ("dados operacionais de monitoramento", "operacional", None),
    ("tabela de recursos humanos", "rh", None),
    ("tabela SOT do dominio comercial", "comercial", "SOT"),
    ("dados de risco e compliance", "risco", None),
    ("tabela do dominio financeiro tipo SOR", "financeiro", "SOR"),
    ("tabela golden source comercial", "comercial", None),
]

for query_text, domain, table_type in medium_queries:
    candidates = by_domain.get(domain, [])
    if table_type:
        candidates = [t for t in candidates if t.get("table_type") == table_type]
    if candidates:
        target = random.choice(candidates)
        queries.append({
            "query": query_text,
            "expected_table_id": target["table_id"],
            "expected_table_name": target["table_name"],
            "domain": domain,
            "difficulty": "medium",
            "category": "domain_type",
        })

# === HARD: Column-based queries ===
hard_queries = [
    ("tabela que tem coluna de CPF", ["cpf"]),
    ("tabela com coluna de email do cliente", ["email"]),
    ("tabela que contem score de credito", ["score"]),
    ("tabela com dados de inadimplencia e dias em atraso", ["inadimplente", "dias_atraso"]),
    ("tabela com coluna de rating interno", ["rating"]),
    ("tabela que tem probabilidade de default", ["pd_12m"]),
    ("tabela com coluna de lifetime value", ["lifetime_value"]),
    ("tabela com dados de churn risk", ["churn_risk"]),
    ("tabela com coluna de salario", ["salario"]),
    ("tabela que tem CNPJ de empresa", ["cnpj"]),
]

for query_text, col_keywords in hard_queries:
    # Find tables that have columns matching these keywords
    matching = []
    for t in all_tables:
        for col in t.get("columns", []):
            col_name = col.get("name", "").lower()
            col_desc = col.get("description", "").lower()
            if any(kw in col_name or kw in col_desc for kw in col_keywords):
                matching.append(t)
                break
    
    if matching:
        target = random.choice(matching)
        queries.append({
            "query": query_text,
            "expected_table_id": target["table_id"],
            "expected_table_name": target["table_name"],
            "domain": target.get("business_domain", ""),
            "difficulty": "hard",
            "category": "column_based",
            "column_keywords": col_keywords,
        })

# === VERY HARD: Vague/conceptual queries ===
very_hard_queries = [
    ("preciso de dados sobre clientes que estao saindo", "churn"),
    ("tabela com informacoes de quanto os clientes gastam", "venda"),
    ("dados sobre quem nao esta pagando em dia", "inadimplencia"),
    ("tabela com informacoes de quem trabalha na empresa", "funcionario"),
    ("preciso de dados sobre quanto os clientes ganham", "renda_mensal"),
    ("tabela que mostra quais produtos mais vendem", "produto"),
    ("dados sobre campanhas que fizemos", "campanha"),
    ("tabela com informacoes de onde os clientes moram", "endereco"),
    ("preciso de dados sobre emprestimos que demos", "emprestimo"),
    ("tabela com avaliacoes dos funcionarios", "avaliacao_desempenho"),
]

for query_text, entity in very_hard_queries:
    candidates = by_entity.get(entity, [])
    if candidates:
        target = random.choice(candidates)
        queries.append({
            "query": query_text,
            "expected_table_id": target["table_id"],
            "expected_table_name": target["table_name"],
            "domain": target.get("business_domain", ""),
            "difficulty": "very_hard",
            "category": "conceptual",
        })

# Deduplicate
seen = set()
unique_queries = []
for q in queries:
    if q["query"] not in seen:
        seen.add(q["query"])
        unique_queries.append(q)

# Shuffle
random.shuffle(unique_queries)

# Save
output = os.path.join(project_root, "data", "evaluations", "test_queries.json")
os.makedirs(os.path.dirname(output), exist_ok=True)
with open(output, "w", encoding="utf-8") as f:
    json.dump(unique_queries, f, indent=2, ensure_ascii=False)

# Print stats
print(f"Generated {len(unique_queries)} test queries")
by_diff = {}
by_cat = {}
for q in unique_queries:
    by_diff[q["difficulty"]] = by_diff.get(q["difficulty"], 0) + 1
    by_cat[q["category"]] = by_cat.get(q["category"], 0) + 1

print("\nBy difficulty:")
for d, c in sorted(by_diff.items()):
    print(f"  {d}: {c}")

print("\nBy category:")
for c, n in sorted(by_cat.items()):
    print(f"  {c}: {n}")

print(f"\nSaved to: {output}")
