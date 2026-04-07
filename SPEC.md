# Technical Specification: 03-BuscadorDados (Serverless RAG Agent)

**Version:** 1.0.0
**Status:** DRAFT / REVIEW
**Architecture Pattern:** Serverless, RAG (Retrieval-Augmented Generation), ReAct Agent
**Core Technologies:** AWS Lambda, Qdrant (Read-Only), Google Gemini, Python 3.11+

---

## 1. Visão Geral (Product Context)

O `03-BuscadorDados` atua no ecossistema de dados corporativos como um orquestrador semântico. Em vez de obrigar o analista de dados a saber em qual banco de dados, *schema* ou tabela uma informação reside, o produto atua como uma interface humana de intenções. 

Este microsserviço isola apenas o fluxo de **Inferência e Recuperação**. O modelo mental da aplicação parte de que os metadados (Tabelas, Colunas e Agrupamentos semânticos) já existem de forma centralizada num Vector Database externo e são indexados independentemente por agentes de extração de metadados em outras partes do ciclo contínuo arquitetural.

### Principais Objetivos da Refatoração
1. **Stateless e Efêmero**: Operar em container de tempo limitado (AWS Lambda). A arquitetura não pode depender de instâncias persistentes longas. O armazenamento de sessão inexiste em disco.
2. **Pegada de Memória Reduzida (< 250 MB)**: O tamanho de distribuição tem que garantir cold-starts de baixa latência e deployments simples evitando containers do Docker Hub pesado.
3. **Robustez via K.I.S.S.**: Abordar de forma modular e altamente "Mockável" (fácil de recriar falhas) a injeção do conector `Qdrant`, o motor `GenAI`, e a interface de Input.

---

## 2. Arquitetura Funcional (System Component Diagram)

\`\`\`mermaid
flowchart TD
    User([Requisição Client / FrontEnd]) -->|HTTP POST| APIGW[AWS API Gateway]
    APIGW -->|Lambda Event Payload| Lambda(Lambda Handler)
    
    subgraph Agent Context
    Lambda -->|1. Setup Caching| AgentCore([Agent Engine / Typer])
    AgentCore -->|2. Expand Query| Tool_Expand(Query Expansion)
    AgentCore -->|3. Route Query| Tools(Tool Registry)
    end
    
    Tools -.->|Semantic Search / Filter| Qdrant[(Qdrant Vector DB - Read Only)]
    AgentCore -.->|Reasoning & Embeddings| Gemini[(Google Gemini API)]
    
    Qdrant -->|Metadata JSON| Tools
    Gemini -->|Action/Final Answer| AgentCore
    AgentCore -->|Response Object| Lambda
    Lambda -->|HTTP 200/500 JSON| APIGW
\`\`\`

---

## 3. Contratos Estritos da Interface (I/O)

Nesta arquitetura baseada em especificações, nada pode flexibilizar a entrada e saída da função de invocação sem sofrer uma falha por validação estrutural.

### 3.1 Lambda Event Input (API Gateway Proxy Event form)

A aplicação espera receber, internamente no Lambda, o formato padrão AWS gerado pelo API Gateway conectado ou invocação síncrona.

**Schema Esperado:**
\`\`\`json
{
  "body": "{\"query\": \"Quero ver tabelas financeiras de risco\", \"filters\": {\"business_domain\": \"Finance\"}}",
  "requestContext": { ... },
  "headers": {
    "Authorization": "Bearer ...",
    "Content-Type": "application/json"
  }
}
\`\`\`

*Restrição:* O Lambda deverá suportar a extração dos filtros auxiliares fornecidos pela interface gráfica.

### 3.2 Lambda Output Response

Todas as respostas devem obrigatoriamente estar envelopadas no formato suportado pelo *API Gateway Proxy Integration*.

**Schema Esperado (Success - 200 OK):**
\`\`\`json
{
  "statusCode": 200,
  "headers": {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*"
  },
  "body": "{\"message\": \"Identifiquei 3 tabelas no banco Oracle relacionadas a risco financeiro...\", \"metadata\": {\"iterations_used\": 2, \"tokens_used\": 1250, \"tables_referenced\": [\"fact_risk\", \"dim_finance\"]}}"
}
\`\`\`

---

## 4. O Ciclo de Execução e Gerenciamento de Estado (Warm Start Strategy)

Lambdas funcionam suspendendo a memória global do processo entre invocação de eventos. No paradigma serverless Python:

1. **Cold Start (0 - 3s)**: O módulo `src.lambda_function` será instanciado na memória RAM.
   - Pydantic models são carregados.
   - Qdrant Client cria o poll de requisições gRPC/REST.
   - Google Gemini SDK carrega escopo local.
   - Um pre-fetching do "tables cache zero-vector" é executado preenchendo a memória RAM (`tables_cache`) e permitindo consultas de metadata de baixo custo via cache de memória para as ferramentas léxicas base do Agente.
2. **Warm Start (< 50ms setup overhead)**: 
   - A requisição `lambda_handler` intercepta a chamada.
   - Variáveis globais (`_agent`) são acessadas sem recriar os modelos de Machine Learning LLM, mantendo o TCP Socket de bancos vetoriais em "Keep-Alive".
3. **Shutdown Phase**: A AWS coleta o Garbage. Nenhum arquivo vital pode estar nos repositórios `/tmp`.

---

## 5. Especificação de Componentes (Core Components)

### 5.1 O Motor RAG (`catalog_agent.agent.*`)
O RAG do Agente implementa a estratégia **ReAct** (Reason+Act). Ele consome as ferramentas repetidas vezes enquanto itera para compreender as intenções vagas das equipes de engenharia/dados.

#### Configurações Fixadas e Constantes:
- **`max_iterations`**: Limite físico absoluto = 5 (evitar infinito loops e Lambda Timeouts que geram custos massivos à Cloud).
- **`max_token_budget`**: 8000 (prevenir que tabelas grandes anexadas ao contexto extrapolem o conector do LLM e esborracem memória).

### 5.2 Estrutura de Ferramentas (Tool Registry)
O Tool Registry é o portão de injeção da dependência. Ferramentas são mapeadas a rotinas puras.

| Nome da Ferramenta | Propósito do Input de Usuário | Contrato de Retorno | Limite de Falha (Timeout) |
|---|---|---|---|
| **SemanticSearchTool** | Realiza busca aproximada de KNN via Embeddings. | Lista ranqueada de \`Dict[str, Any]\` (Tabelas) | < 1.5s TCP Timeout (Qdrant) |
| **KeywordSearchTool** | Busca exata em cache local (`tables_cache`). | Regex Filter Matching | O(N) |
| **FilterSearchTool** | Interseção no Vector DB usando `filters` específicos (e.g. dominio, is_golden_source). | Resultados restritos da Query Vector. | < 1.0s |
| **TableDiffTool** | Comparar Schema das tabelas candidatas antes de sugerir. | String Delta/Markdown descrevendo o diff das colunas. | Computação Local - Instatâneo |

*Comportamento de Borda da Ferramenta*: Seção CRÍTICA. Se a rede flutua com Qdrant `ReadTimeout`, a ferramenta deve retornar uma resposta em string embutida de Recovery ("Erro de Conexão: Tente a ferramenta Kweyword ou avise que o VectorDB falhou.") e **não deve subir (throw) uma Exception crassa**, forçando a Interação do ReAct terminar de forma engenhosa.

---

## 6. Modelos de Dados e Domínio

A lógica do domínio é rígida e protegida via Pydantic 2.0.
Qualquer entrada do Vector Bank (Payload JSON vindo do Qdrant) deve passar por serialização e tipification (`models.py`)

\`\`\`python
class Column(BaseModel):
    name: str = Field(..., max_length=150)
    data_type: str = Field(pattern=r"^[A-Z0-9_\(\)]+$")
    description: Optional[str]

class Table(BaseModel):
    table_id: str
    table_name: str
    is_golden_source: bool = False
    columns: list[Column]
    # Restrição: A representação para o Agent deve extrair 
    # excesso de chaves vazias para não inflacionar o Input Window do Prompt Context.
\`\`\`

---

## 7. Tratamento de Erros, Logs e Observabilidade

Logs são nossa janela única na AWS. A classe ou função de interceptação (Wrapper ou Decorator Root) no lambda deve expor traces estruturados.

| Código de Estado | Situação Geradora | Detalhe Estruturado do Body | Nível Log |
|---|---|---|---|
| **200 OK** | Resposta produzida antes do limite de Iterações | \`"message": resposta, "tokens_used": int\` | INFO |
| **400 Bar Request** | Ausência da chave \`query\` no evento; Body sujo. | \`"error": "Malformed JSON request"\` | WARN |
| **502 Bad Gateway**| O LLM (Gemini) falhou consistentemente após Retrys (Rate Limit Google/IAM). | \`"error": "Upstream Language Model Failure"\` | ERROR |
| **503 Service Unav** | O Vector Store (Qdrant) está inacessível ou negou Auth no Cold Start. | \`"error": "Knowledge Base Down"\` | FATAL |
| **504 Timeout** | Agente travou no pensamento ReAct além dos típicos 25s previstos para função lambda. | \`"error": "Agent Execution Timeout"\` | ERROR |

**Standardização de Resposta de Erros:**
\`\`\`python
import json
def build_error(status: int, code: str, msg: str) -> dict:
   # logger.error(code, extra={"error": msg}) # Emit metrics
   return {
       "statusCode": status,
       "body": json.dumps({"error_code": code, "details": msg})
   }
\`\`\`

---

## 8. Estratégia de Testes (Test Plan)

A abordagem será 100% orientada a Red-Green-Refactor (TDD).

### 8.1 Unit Tests (Sem Bater na Rede GenAI / DB)
- `tests/unit/test_lambda_handler.py`: Deve utilizar `unittest.mock.patch` sobre `get_agent()` para garantir que retornos de Mock Agent sejam envelopados em 200, sem invocar Gemini.
- `tests/unit/test_tools.py`: O Qdrant SDK deve ser "patched" usando Pytest fixtures para retornar vetores fictícios. Validaremos a lógica de formatação do Context/String RAG.

### 8.2 Integration Tests (Com Qdrant Mock Server)
A suíte `tests/integration/` vai usar QdrantLocal (Memory only) via `qdrant-client[local]` e injetar 5 tabelas falsas. Vamos testar o _routing_ entre ferramentas do AgentContext (validar que o Request usa Keyword Tool versus Vector Search logicamente).

### 8.3 Performance Assertions
A Spec demanda o pacote ser pequeno (<250MB). O script do CI/CD fará a conta lógica do footprint da dependência durante `pip install` em pasta zip testando estaticamente a integridade física do pacote.
