# Data Catalog Agent

Agente buscador de tabelas em catálogo de dados baseado em **A-RAG** (Agentic Retrieval-Augmented Generation). Encontre a tabela mais adequada a partir de intenções de busca, mesmo com descrições vagas ou imprecisas.

## Como Funciona

Diferente de busca tradicional (que requer nome exato da tabela), o Data Catalog Agent usa um **agente AI com retrieval hierárquico multi-vector** que:

1. **Analisa** sua intenção de busca e gera variações conceituais
2. **Busca** por keywords, similaridade semântica e filtros estruturados
3. **Consulta** buscas validadas e mapeamentos de produto
4. **Lê** os metadados completos das tabelas candidatas
5. **Avalia** qualidade, domínio, tempestividade, e cobertura
6. **Retorna** a melhor tabela com evidências e alternativas

### Exemplos

```
Input: "preciso da tabela com dados de churn de clientes"
→ fct_churn_cliente (db_comercial, SOR, qualidade 97%, D-1)
→ Domínio: Comercial | Golden Source: Sim | Acessos: 15.420
→ Confiança: 96%

Input: "tabela golden source do domínio financeiro, qualidade acima de 95%"
→ dim_produto_financeiro (db_financeiro, SOR, qualidade 99%, D-1)
→ Confiança: 98%

Input: "tabela de clientes"
→ Encontrei em 3 domínios:
  COMERCIAL: dim_cliente (segmento, churn, potencial)
  RISCO: cliente_risco (score, inadimplência, garantia)
  MARKETING: cliente_marketing (campanhas, engajamento)
→ Qual perspectiva você precisa?
```

## Stack

| Componente | Tecnologia |
|---|---|
| LLM | Google Gemini `gemini-3.1-flash-lite-preview` |
| Embeddings | Google Gemini `gemini-embedding-2-preview` (3072 dim) |
| Vector DB | Qdrant (5 collections, ~900K vetores) |
| Data Source | Data Mesh (SQL/API) |
| CLI | Typer |

## Problemas Endereçados

| Problema | Solução |
|---|---|
| Metadados pobres | Enriquecimento via LLM |
| Tabelas com 500+ colunas | Column grouping semântico |
| Mesmo conceito em tabelas diferentes | Context-aware column matching |
| Informações parciais de carteira | Portfolio coverage analysis |
| Tabelas quase idênticas | Differential column detection + dedup |
| Mesma conceito, tempestividade diferente | Timeliness-aware ranking |
| Mesmo conceito, domínios diferentes | Domain-aware disambiguation |

## Instalação

```bash
cd 02-Catalogo
uv sync
cp .env.example .env
# Edite .env e adicione sua GEMINI_API_KEY + conexão Data Mesh
```

## Uso

### Ingestão

```bash
uv run scripts/ingest.py
```

### Busca

```bash
# Modo interativo
uv run cli/search.py

# Busca direta
uv run cli/search.py --query "dados de churn de clientes"
```

### Avaliação

```bash
uv run scripts/evaluate.py --dataset data/evaluations/test_queries.json
```

## Arquitetura

```
Data Mesh → Extractor → Enricher → Multi-Vector Embedder → Qdrant
                                                    ↓
Usuário → Agente ReAct → 8 Tools → Hybrid Scoring (13 componentes) → Resultado
```

## Estrutura do Projeto

```
02-Catalogo/
├── .specify/              # Spec-driven development artifacts
├── src/catalog_agent/     # Código principal
│   ├── core/              # Models, LLM client, context
│   ├── ingest/            # Data Mesh connector, enricher, grouper
│   ├── embedder/          # Gemini embeddings
│   ├── index/             # Vector store operations
│   ├── tools/             # 8 A-RAG tools
│   ├── agent/             # ReAct agent + analyzers
│   └── search/            # Hybrid scoring + reranking + dedup
├── scripts/               # Ingest, evaluate
├── cli/                   # Interactive CLI
├── tests/                 # Test suite
├── data/                  # Sample tables, evaluations
└── configs/               # Configuration files
```

## Métricas Target

| Métrica | Target |
|---|---|
| Recall@1 | ≥ 80% |
| Recall@5 | ≥ 95% |
| Latência média | < 10s |
| Custo por query | < $0.05 |
| Test coverage | ≥ 80% |
| Deduplicação efetiva | < 5% resultados duplicados |

## Desenvolvimento

```bash
uv run pytest
uv run pytest --cov=src/catalog_agent --cov-report=html
uv run ruff check src/
uv run mypy src/
```

## License

MIT
