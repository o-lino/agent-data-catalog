# Data Catalog Agent — Specification

## 1. Visão do Produto

**Nome:** Data Catalog Agent  
**Problema:** Analistas, engenheiros de dados e cientistas precisam encontrar tabelas adequadas em um catálogo com **60K+ tabelas** distribuídas em um ambiente **Data Mesh**. Busca tradicional (nome exato, filtros manuais) falha porque o usuário nem sempre sabe o nome da tabela — ele sabe o que **precisa encontrar** (ex: "tabela com dados de churn de clientes").

**Solução:** Um agente AI que usa **retrieval hierárquico agêntico (A-RAG)** com **multi-vector retrieval** para identificar a tabela mais adequada com base na intenção do usuário, considerando similaridade semântica, qualidade, tipo, domínio, popularidade, validações prévias e mapeamentos de produto.

## 2. User Journeys

### Journey 1: Busca por Conceito de Negócio
```
Usuário: "preciso da tabela com dados de churn de clientes"
Agente: → query_expansion ("churn", "cancelamento", "attrition", "evasão")
        → semantic_search (table-level + column-level)
        → filter_search (domínio comercial)
        → validated_search_lookup (buscas similares validadas)
        → read_table_metadata (top 3 candidatas)
        → portfolio_analyzer (parcial vs consolidada)
        → "fct_churn_cliente (db_comercial, SOR, qualidade 97%, D-1)"
        → Confiança: 96%
```

### Journey 2: Busca por Colunas Específicas
```
Usuário: "quero uma tabela que tenha CPF e email do cliente"
Agente: → keyword_search (CPF, email)
        → semantic_search (colunas de identificação + contato)
        → read_table_metadata (verifica colunas exatas)
        → domain_disambiguator (3 domínios têm CPF)
        → "dim_cliente_completo (db_comercial) — tem cpf, email, nome"
        → Confiança: 93%
```

### Journey 3: Busca com Filtros Estruturados
```
Usuário: "tabela golden source do domínio financeiro, qualidade acima de 95%"
Agente: → filter_search (golden_source=true, domain=financeiro, min_quality=95)
        → semantic_search (refinamento conceitual)
        → read_table_metadata (verificação)
        → "dim_produto_financeiro (db_financeiro, SOR, qualidade 99%, D-1)"
        → Confiança: 98%
```

### Journey 4: Busca por Produto de Dados
```
Usuário: "quais tabelas preciso para o produto Score de Crédito?"
Agente: → product_data_lookup (produto: "Score de Crédito")
        → semantic_search (validação cruzada)
        → read_table_metadata (todas as tabelas mapeadas)
        → "5 tabelas mapeadas para este produto:"
        → "  1. dim_cliente_completo (prioridade 1)"
        → "  2. fct_transacoes_consolidado (prioridade 1)"
        → "  3. dim_garantias_ativas (prioridade 2)"
        → "  4. fct_score_historico (prioridade 1)"
        → "  5. fct_inadimplencia (prioridade 2)"
```

### Journey 5: Busca Ambígua com Múltiplas Perspectivas
```
Usuário: "tabela de clientes"
Agente: → semantic_search ("clientes")
        → domain_disambiguator (detecta multi-domínio)
        → "Encontrei 'cliente' em 3 domínios:"
        → "  COMERCIAL: dim_cliente (segmento, churn, potencial)"
        → "  RISCO: cliente_risco (score, inadimplência, garantia)"
        → "  MARKETING: cliente_marketing (campanhas, engajamento)"
        → "Qual perspectiva você precisa?"
```

### Journey 6: Busca com Tabelas Parciais vs Consolidadas
```
Usuário: "dados de carteira de clientes"
Agente: → semantic_search ("carteira clientes")
        → portfolio_analyzer (detecta parciais + consolidada)
        → "OPÇÃO 1 — Consolidada: fct_carteira_consolidada (D-2, qualidade 94%)"
        → "OPÇÃO 2 — Parciais (D-1):"
        → "  fct_carteira_varejo (PF), fct_carteira_atacado (PJ), fct_carteira_privado"
        → "Qual abordagem atende melhor?"
```

## 3. Requisitos Funcionais

| ID | Requisito | Critério de Aceitação |
|---|---|---|
| RF-01 | Ingestão de metadados do Data Mesh | Conecta, extrai tabelas + colunas + metadados |
| RF-02 | Enriquecimento de metadados pobres | LLM gera descrições para tabelas/colunas sem metadata |
| RF-03 | Column grouping para tabelas grandes | Tabelas 500+ colunas agrupadas semanticamente |
| RF-04 | Multi-vector embedding | Table-level + column-level + column-group embeddings |
| RF-05 | Busca por keywords | Match em: nome_tabela, nome_coluna, database, tags |
| RF-06 | Busca semântica | Similaridade em: descrições de tabela + colunas + grupos |
| RF-07 | Busca por filtros estruturados | Filtros: tipo, domínio, qualidade, golden source, tempestividade |
| RF-08 | Lookup de buscas validadas | Match semântico com queries previamente validadas |
| RF-09 | Lookup de produtos x dados | Mapeamento produto → tabelas recomendadas |
| RF-10 | Leitura de metadados completos | Acesso a TODAS as propriedades da tabela |
| RF-11 | Agente ReAct iterativo | Loop ação→observação→raciocínio, decide quando parar |
| RF-12 | Query expansion | Gera variações conceituais da query |
| RF-13 | Portfolio coverage analysis | Detecta tabelas parciais vs consolidadas |
| RF-14 | Domain disambiguation | Identifica e separa por domínio de negócio |
| RF-15 | Table diff detection | Detecta diferenças entre tabelas semanticamente similares |
| RF-16 | Timeliness-aware ranking | Considera D-0, D-1, D-n no ranking |
| RF-17 | Confidence scoring | Score 0-100% com evidências e tradeoffs |
| RF-18 | Context tracker | Evita re-ler tabelas já acessadas |
| RF-19 | Token budget | Limite configurável por query |
| RF-20 | CLI interativo | Interface de busca via terminal |
| RF-21 | Deduplicação | Tabelas >95% similares são consolidadas no resultado |

## 4. Requisitos Não-Funcionais

| ID | Requisito | Métrica |
|---|---|---|
| RNF-01 | Precisão | Recall@5 ≥ 90% para queries conhecidas |
| RNF-02 | Velocidade | Resposta em < 10s para queries simples |
| RNF-03 | Escala | Suporte a 60K+ tabelas (~900K vetores) |
| RNF-04 | Custo | < $0.05 por busca |
| RNF-05 | Confiabilidade | Agente retry automático se confiança < 70% |
| RNF-06 | Freshness | Ingestão incremental a cada 24h |

## 5. Problemas Críticos Endereçados

### P1: Metadados de Qualidade Variável
- Tabelas sem descrição têm descrição gerada por LLM
- Colunas sem descrição têm descrição inferida pelo nome + contexto
- Metadata enricher roda durante ingestão

### P2: Tabelas com Centenas de Colunas (500+)
- Column grouping semântico antes do embedding
- Embedding por grupo de colunas, não por coluna individual
- Grupos: identificadores, endereços, valores, datas, status, etc.

### P3: Colunas com Mesmo Conceito em Tabelas Diferentes
- Context-aware column matching: domínio da tabela influencia o score
- Agente explica diferenças contextuais ao usuário

### P4: Informações Parciais de Carteira
- Portfolio coverage analysis detecta parciais vs consolidadas
- Agente apresenta ambas as opções com tradeoffs

### P5: Tabelas Quase Idênticas com Uma Coluna Diferente
- Differential column detection entre candidatas similares
- Deduplicação automática: mantém a mais completa
- Agente nota a diferença ao usuário

### P6: Mesmo Conceito, Tempestividade Diferente
- Timeliness-aware ranking: detecta necessidade na query
- D-0, D-1, D-n são fatores ativos de scoring
- Agente pergunta se necessário

### P7: Mesmo Conceito, Domínios Diferentes
- Domain-aware disambiguation
- Agrupa resultados por domínio quando query é ambígua
- Boost forte quando domínio da query match com domínio da tabela

## 6. Scope Boundaries

### IN SCOPE
- Tabelas de catálogo de dados (metadados)
- Busca por: nome, descrição, colunas, domínio, tipo, qualidade
- Filtros estruturados: tipo (SOR/SOT/SPEC), domínio, golden source, qualidade mínima
- Buscas validadas por produtores/consumidores
- Mapeamento produtos x melhores dados
- Interface CLI
- Ingestão via Data Mesh

### OUT OF SCOPE
- Query execution nas tabelas (só metadados)
- Data profiling real-time
- Interface web (fase futura)
- Linhagem de dados (fase futura)
- Busca cross-modal (embedding é multimodal, mas v1 usa apenas texto)

## 7. Métricas de Sucesso

| Métrica | Target |
|---|---|
| Recall@1 | ≥ 80% |
| Recall@5 | ≥ 95% |
| Latência média | < 10s |
| Custo por query | < $0.05 |
| Confiança média | ≥ 85% |
| Test coverage | ≥ 80% |
| Deduplicação efetiva | < 5% resultados duplicados |
