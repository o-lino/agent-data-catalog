"""Generate 10K realistic test tables with full variability and complexity."""

from __future__ import annotations

import json
import os
import random
import sys
from datetime import datetime, timedelta

random.seed(42)

# ============================================================
# CONFIGURATION
# ============================================================

NUM_TABLES = 10_000
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "sample_tables")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================
# DOMAIN DEFINITIONS
# ============================================================

DOMAINS = {
    "comercial": {
        "databases": ["db_comercial", "db_vendas", "db_marketing"],
        "schemas": ["comercial", "vendas", "marketing", "crm"],
        "table_prefixes": ["dim", "fct", "agg", "stg"],
        "entities": [
            "cliente", "produto", "venda", "pedido", "contrato",
            "campanha", "lead", "oportunidade", "canal", "regiao",
            "categoria_produto", "marca", "fornecedor", "loja",
            "churn", "retencao", "upsell", "cross_sell",
            "score_satisfacao", "nps", "ticket_medio",
        ],
        "column_templates": {
            "cliente": [
                ("sk_cliente", "BIGINT", "Chave substituta do cliente", True),
                ("cpf_cliente", "VARCHAR(11)", "CPF do cliente", False),
                ("nm_cliente", "VARCHAR(200)", "Nome completo do cliente", False),
                ("email_cliente", "VARCHAR(150)", "Email principal para contato", False),
                ("telefone_cliente", "VARCHAR(20)", "Telefone de contato", False),
                ("dt_nascimento", "DATE", "Data de nascimento", False),
                ("cd_sexo", "CHAR(1)", "Sexo: M/F", False),
                ("cd_estado_civil", "VARCHAR(20)", "Estado civil", False),
                ("vl_renda_mensal", "DECIMAL(15,2)", "Renda mensal declarada", False),
                ("cd_segmento", "VARCHAR(50)", "Segmento do cliente", False),
                ("dt_cadastro", "TIMESTAMP", "Data de cadastro", False),
                ("st_ativo", "BOOLEAN", "Cliente ativo", False),
            ],
            "produto": [
                ("sk_produto", "BIGINT", "Chave substituta do produto", True),
                ("cd_produto", "VARCHAR(50)", "Codigo do produto", False),
                ("nm_produto", "VARCHAR(200)", "Nome do produto", False),
                ("cd_categoria", "VARCHAR(50)", "Categoria do produto", False),
                ("cd_marca", "VARCHAR(50)", "Marca do produto", False),
                ("vl_preco", "DECIMAL(15,2)", "Preco de venda", False),
                ("vl_custo", "DECIMAL(15,2)", "Custo do produto", False),
                ("st_disponivel", "BOOLEAN", "Produto disponivel", False),
                ("dt_lancamento", "DATE", "Data de lancamento", False),
            ],
            "venda": [
                ("sk_venda", "BIGINT", "Chave substituta da venda", True),
                ("sk_cliente", "BIGINT", "Chave do cliente", False),
                ("sk_produto", "BIGINT", "Chave do produto", False),
                ("sk_loja", "BIGINT", "Chave da loja", False),
                ("dt_venda", "DATE", "Data da venda", False),
                ("vl_venda", "DECIMAL(15,2)", "Valor total da venda", False),
                ("qt_itens", "INTEGER", "Quantidade de itens", False),
                ("vl_desconto", "DECIMAL(15,2)", "Valor do desconto aplicado", False),
                ("cd_forma_pagto", "VARCHAR(50)", "Forma de pagamento", False),
                ("cd_canal_venda", "VARCHAR(50)", "Canal de venda", False),
            ],
            "churn": [
                ("sk_churn", "BIGINT", "Chave substituta", True),
                ("sk_cliente", "BIGINT", "Chave do cliente", False),
                ("dt_referencia", "DATE", "Data de referencia", False),
                ("fl_churn", "BOOLEAN", "Indicador de churn", False),
                ("vl_risco_churn", "DECIMAL(5,4)", "Probabilidade de churn", False),
                ("cd_motivo_churn", "VARCHAR(100)", "Motivo do churn", False),
                ("nr_dias_sem_compra", "INTEGER", "Dias desde ultima compra", False),
                ("vl_ticket_medio_3m", "DECIMAL(15,2)", "Ticket medio ultimos 3 meses", False),
                ("nr_compras_3m", "INTEGER", "Numero de compras ultimos 3 meses", False),
                ("nr_reclamacoes_3m", "INTEGER", "Numero de reclamacoes ultimos 3 meses", False),
            ],
            "campanha": [
                ("sk_campanha", "BIGINT", "Chave substituta da campanha", True),
                ("nm_campanha", "VARCHAR(200)", "Nome da campanha", False),
                ("cd_canal", "VARCHAR(50)", "Canal da campanha", False),
                ("dt_inicio", "DATE", "Data de inicio", False),
                ("dt_fim", "DATE", "Data de fim", False),
                ("vl_orcamento", "DECIMAL(15,2)", "Orcamento da campanha", False),
                ("nr_alcance", "INTEGER", "Alcance da campanha", False),
                ("nr_conversoes", "INTEGER", "Numero de conversoes", False),
                ("vl_roi", "DECIMAL(10,4)", "Retorno sobre investimento", False),
            ],
        },
    },
    "financeiro": {
        "databases": ["db_financeiro", "db_credito", "db_investimentos"],
        "schemas": ["financeiro", "credito", "investimentos", "cobranca"],
        "table_prefixes": ["dim", "fct", "agg", "stg"],
        "entities": [
            "conta", "transacao", "emprestimo", "pagamento",
            "cartao_credito", "fatura", "investimento", "portfolio",
            "score_credito", "inadimplencia", "garantia",
            "taxa_juros", "parcela", "amortizacao",
            "cliente_financeiro", "produto_financeiro",
        ],
        "column_templates": {
            "conta": [
                ("sk_conta", "BIGINT", "Chave substituta da conta", True),
                ("sk_cliente", "BIGINT", "Chave do cliente", False),
                ("cd_agencia", "VARCHAR(10)", "Numero da agencia", False),
                ("cd_conta", "VARCHAR(20)", "Numero da conta", False),
                ("cd_tipo_conta", "VARCHAR(50)", "Tipo da conta", False),
                ("dt_abertura", "DATE", "Data de abertura", False),
                ("vl_saldo", "DECIMAL(15,2)", "Saldo atual", False),
                ("vl_limite", "DECIMAL(15,2)", "Limite disponivel", False),
                ("st_ativa", "BOOLEAN", "Conta ativa", False),
            ],
            "transacao": [
                ("sk_transacao", "BIGINT", "Chave substituta da transacao", True),
                ("sk_conta", "BIGINT", "Chave da conta", False),
                ("dt_transacao", "TIMESTAMP", "Data e hora da transacao", False),
                ("vl_transacao", "DECIMAL(15,2)", "Valor da transacao", False),
                ("cd_tipo_transacao", "VARCHAR(50)", "Tipo da transacao", False),
                ("cd_categoria", "VARCHAR(50)", "Categoria MCC", False),
                ("cd_estabelecimento", "VARCHAR(200)", "Nome do estabelecimento", False),
                ("fl_internacional", "BOOLEAN", "Transacao internacional", False),
                ("nr_parcelas", "INTEGER", "Numero de parcelas", False),
            ],
            "emprestimo": [
                ("sk_emprestimo", "BIGINT", "Chave substituta", True),
                ("sk_cliente", "BIGINT", "Chave do cliente", False),
                ("vl_principal", "DECIMAL(15,2)", "Valor principal", False),
                ("vl_taxa_juros", "DECIMAL(8,4)", "Taxa de juros anual", False),
                ("nr_parcelas", "INTEGER", "Numero de parcelas", False),
                ("vl_parcela", "DECIMAL(15,2)", "Valor da parcela", False),
                ("dt_contratacao", "DATE", "Data de contratacao", False),
                ("dt_vencimento", "DATE", "Data de vencimento", False),
                ("cd_status", "VARCHAR(50)", "Status do emprestimo", False),
                ("vl_saldo_devedor", "DECIMAL(15,2)", "Saldo devedor atual", False),
                ("nr_dias_atraso", "INTEGER", "Dias em atraso", False),
            ],
            "score_credito": [
                ("sk_score", "BIGINT", "Chave substituta", True),
                ("sk_cliente", "BIGINT", "Chave do cliente", False),
                ("dt_referencia", "DATE", "Data de referencia", False),
                ("vl_score", "INTEGER", "Score de credito (300-850)", False),
                ("fl_inadimplente", "BOOLEAN", "Indicador de inadimplencia", False),
                ("vl_renda_comprovada", "DECIMAL(15,2)", "Renda comprovada", False),
                ("nr_contas_ativas", "INTEGER", "Numero de contas ativas", False),
                ("nr_consultas_6m", "INTEGER", "Consultas nos ultimos 6 meses", False),
                ("vl_limite_total", "DECIMAL(15,2)", "Limite total disponivel", False),
                ("pc_utilizacao_limite", "DECIMAL(5,2)", "Percentual de utilizacao", False),
            ],
        },
    },
    "risco": {
        "databases": ["db_risco", "db_compliance"],
        "schemas": ["risco", "compliance", "auditoria"],
        "table_prefixes": ["dim", "fct", "agg"],
        "entities": [
            "cliente_risco", "operacao_risco", "garantia",
            "provisao", "classificacao_risco", "rating",
            "evento_perda", "exposicao", "lgd", "ead",
            "stress_test", "var", "basileia",
        ],
        "column_templates": {
            "cliente_risco": [
                ("sk_cliente_risco", "BIGINT", "Chave substituta", True),
                ("sk_cliente", "BIGINT", "Chave do cliente comercial", False),
                ("cd_rating_interno", "VARCHAR(10)", "Rating interno", False),
                ("cd_rating_externo", "VARCHAR(10)", "Rating externo (S&P/Moody)", False),
                ("vl_pd_12m", "DECIMAL(8,6)", "Probabilidade de default 12 meses", False),
                ("vl_lgd", "DECIMAL(5,4)", "Loss given default", False),
                ("vl_ead", "DECIMAL(15,2)", "Exposure at default", False),
                ("vl_capital_regulatorio", "DECIMAL(15,2)", "Capital regulatorio", False),
                ("dt_ultima_avaliacao", "DATE", "Data da ultima avaliacao", False),
                ("cd_setor_economico", "VARCHAR(100)", "Setor economico", False),
            ],
            "garantia": [
                ("sk_garantia", "BIGINT", "Chave substituta", True),
                ("sk_operacao", "BIGINT", "Chave da operacao", False),
                ("cd_tipo_garantia", "VARCHAR(50)", "Tipo de garantia", False),
                ("vl_garantia", "DECIMAL(15,2)", "Valor da garantia", False),
                ("dt_vencimento_garantia", "DATE", "Vencimento da garantia", False),
                ("cd_status", "VARCHAR(50)", "Status da garantia", False),
            ],
        },
    },
    "cadastro": {
        "databases": ["db_cadastro", "db_mdm"],
        "schemas": ["cadastro", "mdm", "pessoa"],
        "table_prefixes": ["dim", "stg"],
        "entities": [
            "pessoa_fisica", "pessoa_juridica", "endereco",
            "documento", "contato", "relacionamento",
            "vinculo", "dependente", "procurador",
        ],
        "column_templates": {
            "pessoa_fisica": [
                ("sk_pessoa", "BIGINT", "Chave substituta da pessoa", True),
                ("cpf", "VARCHAR(11)", "CPF", False),
                ("nm_pessoa", "VARCHAR(200)", "Nome completo", False),
                ("nm_mae", "VARCHAR(200)", "Nome da mae", False),
                ("dt_nascimento", "DATE", "Data de nascimento", False),
                ("cd_sexo", "CHAR(1)", "Sexo", False),
                ("cd_nacionalidade", "VARCHAR(50)", "Nacionalidade", False),
                ("cd_estado_naturalidade", "CHAR(2)", "Estado de naturalidade", False),
                ("cd_escolaridade", "VARCHAR(50)", "Escolaridade", False),
                ("cd_estado_civil", "VARCHAR(20)", "Estado civil", False),
                ("dt_ultima_atualizacao", "TIMESTAMP", "Ultima atualizacao cadastral", False),
                ("fl_validado", "BOOLEAN", "Cadastro validado", False),
            ],
            "pessoa_juridica": [
                ("sk_pessoa_juridica", "BIGINT", "Chave substituta", True),
                ("cnpj", "VARCHAR(14)", "CNPJ", False),
                ("nm_fantasia", "VARCHAR(200)", "Nome fantasia", False),
                ("nm_razao_social", "VARCHAR(200)", "Razao social", False),
                ("cd_natureza_juridica", "VARCHAR(10)", "Natureza juridica", False),
                ("cd_porte_empresa", "VARCHAR(50)", "Porte da empresa", False),
                ("cd_setor", "VARCHAR(100)", "Setor de atuacao", False),
                ("vl_capital_social", "DECIMAL(15,2)", "Capital social", False),
                ("dt_abertura", "DATE", "Data de abertura", False),
                ("st_ativa", "BOOLEAN", "Empresa ativa", False),
            ],
            "endereco": [
                ("sk_endereco", "BIGINT", "Chave substituta", True),
                ("sk_pessoa", "BIGINT", "Chave da pessoa", False),
                ("cd_tipo_logradouro", "VARCHAR(50)", "Tipo de logradouro", False),
                ("nm_logradouro", "VARCHAR(200)", "Nome do logradouro", False),
                ("nr_logradouro", "VARCHAR(20)", "Numero", False),
                ("nm_complemento", "VARCHAR(100)", "Complemento", False),
                ("nm_bairro", "VARCHAR(100)", "Bairro", False),
                ("nm_cidade", "VARCHAR(100)", "Cidade", False),
                ("cd_estado", "CHAR(2)", "Estado (UF)", False),
                ("cd_cep", "VARCHAR(8)", "CEP", False),
                ("cd_pais", "VARCHAR(50)", "Pais", False),
                ("cd_tipo_endereco", "VARCHAR(50)", "Tipo: residencial/comercial", False),
            ],
        },
    },
    "operacional": {
        "databases": ["db_operacional", "db_eventos", "db_logs"],
        "schemas": ["operacional", "eventos", "logs", "monitoramento"],
        "table_prefixes": ["fct", "stg", "log"],
        "entities": [
            "evento_sistema", "log_acesso", "log_transacao",
            "metrica_performance", "alerta", "incidente",
            "job_execucao", "batch_processamento", "fila_mensagem",
            "api_requisicao", "erro_aplicacao",
        ],
        "column_templates": {
            "evento_sistema": [
                ("sk_evento", "BIGINT", "Chave substituta", True),
                ("dt_evento", "TIMESTAMP", "Data e hora do evento", False),
                ("cd_tipo_evento", "VARCHAR(100)", "Tipo do evento", False),
                ("cd_severidade", "VARCHAR(20)", "Severidade", False),
                ("nm_sistema_origem", "VARCHAR(100)", "Sistema de origem", False),
                ("nm_modulo", "VARCHAR(100)", "Modulo do sistema", False),
                ("ds_mensagem", "TEXT", "Mensagem do evento", False),
                ("sk_usuario", "BIGINT", "Chave do usuario", False),
                ("cd_ip_origem", "VARCHAR(45)", "IP de origem", False),
            ],
            "log_acesso": [
                ("sk_log", "BIGINT", "Chave substituta", True),
                ("dt_acesso", "TIMESTAMP", "Data e hora do acesso", False),
                ("sk_usuario", "BIGINT", "Chave do usuario", False),
                ("nm_recurso", "VARCHAR(200)", "Recurso acessado", False),
                ("cd_acao", "VARCHAR(50)", "Acao realizada", False),
                ("cd_status_http", "INTEGER", "Status HTTP", False),
                ("nr_tempo_resposta_ms", "INTEGER", "Tempo de resposta em ms", False),
                ("cd_ip", "VARCHAR(45)", "IP do cliente", False),
                ("nm_user_agent", "VARCHAR(500)", "User agent", False),
            ],
        },
    },
    "rh": {
        "databases": ["db_rh", "db_pessoal"],
        "schemas": ["rh", "pessoal", "folha", "beneficios"],
        "table_prefixes": ["dim", "fct"],
        "entities": [
            "funcionario", "cargo", "departamento",
            "folha_pagamento", "ferias", "beneficio",
            "avaliacao_desempenho", "treinamento",
            "ponto", "hora_extra",
        ],
        "column_templates": {
            "funcionario": [
                ("sk_funcionario", "BIGINT", "Chave substituta", True),
                ("cpf_funcionario", "VARCHAR(11)", "CPF do funcionario", False),
                ("nm_funcionario", "VARCHAR(200)", "Nome do funcionario", False),
                ("sk_cargo", "BIGINT", "Chave do cargo", False),
                ("sk_departamento", "BIGINT", "Chave do departamento", False),
                ("sk_gerente", "BIGINT", "Chave do gerente", False),
                ("dt_admissao", "DATE", "Data de admissao", False),
                ("dt_demissao", "DATE", "Data de demissao", False),
                ("vl_salario", "DECIMAL(15,2)", "Salario base", False),
                ("cd_tipo_contrato", "VARCHAR(50)", "Tipo de contrato", False),
                ("cd_status", "VARCHAR(50)", "Status: ativo/afastado/demitido", False),
            ],
        },
    },
}

# ============================================================
# TABLE TYPE DISTRIBUTION
# ============================================================

TABLE_TYPE_WEIGHTS = {"SOR": 0.4, "SOT": 0.35, "SPEC": 0.25}

# ============================================================
# QUALITY DISTRIBUTION
# ============================================================

def generate_quality() -> float:
    """Generate realistic quality percentage with bimodal distribution."""
    r = random.random()
    if r < 0.3:
        return round(random.uniform(95, 99.9), 1)  # High quality
    elif r < 0.6:
        return round(random.uniform(85, 95), 1)  # Medium quality
    elif r < 0.85:
        return round(random.uniform(70, 85), 1)  # Low quality
    else:
        return round(random.uniform(40, 70), 1)  # Very low quality


# ============================================================
# UPDATE FREQUENCY
# ============================================================

UPDATE_FREQ_WEIGHTS = ["D-0", "D-1", "D-1", "D-1", "D-2", "D-3", "D-7", "D-15", "D-30"]

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def weighted_choice(choices: dict) -> str:
    items = list(choices.keys())
    weights = list(choices.values())
    return random.choices(items, weights=weights, k=1)[0]


def random_date(start_year: int = 2020, end_year: int = 2026) -> str:
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 4, 1)
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).isoformat()


def generate_column_name(base: str, variant: int) -> str:
    """Generate variant column names."""
    suffixes = ["", "_v2", "_bkp", "_aux", "_temp", "_old", "_novo", "_alt", "_2", "_3"]
    if variant > 0 and variant < len(suffixes):
        return base + suffixes[variant]
    return base


def generate_extra_columns(base_columns: list, target_count: int) -> list:
    """Generate extra columns to reach target count."""
    extra_types = [
        ("vl_", "DECIMAL(15,2)", "Valor"),
        ("nr_", "INTEGER", "Numero"),
        ("dt_", "DATE", "Data"),
        ("cd_", "VARCHAR(50)", "Codigo"),
        ("nm_", "VARCHAR(200)", "Nome"),
        ("ds_", "VARCHAR(500)", "Descricao"),
        ("st_", "VARCHAR(50)", "Status"),
        ("fl_", "BOOLEAN", "Flag"),
        ("pc_", "DECIMAL(5,2)", "Percentual"),
        ("qt_", "INTEGER", "Quantidade"),
    ]

    extra = []
    prefixes = ["auxiliar", "complementar", "adicional", "extra", "temporario",
                "historico", "calculado", "derivado", "importado", "exportado"]

    for i in range(target_count - len(base_columns)):
        prefix = random.choice(extra_types)
        name = f"{prefix[0]}campo_{i+1:03d}"
        desc = f"{prefix[2]} {random.choice(prefixes)} {i+1}"
        extra.append((name, prefix[1], desc, False))

    return extra


def generate_metadata_quality(table: dict, domain: str, entity: str) -> dict:
    """Apply metadata quality variability."""
    r = random.random()

    if r < 0.15:
        # Very poor metadata - almost nothing
        table["description"] = ""
        for col in table["columns"]:
            if random.random() < 0.8:
                col["description"] = ""
    elif r < 0.35:
        # Poor metadata - minimal descriptions
        table["description"] = f"Tabela {table['table_name']}"
        for col in table["columns"]:
            if random.random() < 0.6:
                col["description"] = ""
    elif r < 0.7:
        # Good metadata - most fields filled
        pass  # Already has good metadata from templates
    else:
        # Excellent metadata - enriched descriptions
        table["description"] = (
            f"Tabela {table['table_type']} do dominio {domain} contendo "
            f"dados de {entity} para analise e reportes gerenciais. "
            f"Atualizada com frequencia {table['update_frequency']}."
        )

    return table


def generate_partial_carteira_tables(domain_data: dict, base_id: int) -> list:
    """Generate partial portfolio tables (varejo, atacado, privado)."""
    tables = []
    segmentos = [
        ("varejo", "Pessoa fisica - varejo", 5_000_000),
        ("atacado", "Pessoa juridica - atacado", 500_000),
        ("privado", "Clientes private - alta renda", 50_000),
    ]

    for seg_name, seg_desc, record_count in segmentos:
        cols = [
            ("sk_carteira", "BIGINT", "Chave substituta", True),
            ("sk_cliente", "BIGINT", "Chave do cliente", False),
            ("dt_referencia", "DATE", "Data de referencia", False),
            ("vl_saldo_carteira", "DECIMAL(15,2)", "Saldo da carteira", False),
            ("vl_rendimento", "DECIMAL(15,2)", "Rendimento do periodo", False),
            ("nr_produtos_contratados", "INTEGER", "Numero de produtos", False),
            ("cd_segmento", "VARCHAR(50)", f"Segmento: {seg_name}", False),
            ("vl_ticket_medio", "DECIMAL(15,2)", "Ticket medio", False),
            ("nr_dias_relacionamento", "INTEGER", "Dias de relacionamento", False),
            ("fl_churn_risco", "BOOLEAN", "Risco de churn", False),
        ]

        table = {
            "table_id": f"db_comercial_fct_carteira_{seg_name}",
            "table_name": f"fct_carteira_{seg_name}",
            "database": "db_comercial",
            "schema_name": "comercial",
            "description": f"Fato de carteira - segmento {seg_name}. {seg_desc}. ~{record_count:,} registros.",
            "table_type": random.choice(["SOR", "SOT"]),
            "is_golden_source": seg_name == "varejo",
            "business_domain": "comercial",
            "quality_pct": generate_quality(),
            "access_count": random.randint(1000, 20000),
            "update_frequency": "D-1",
            "last_updated": random_date(2025, 2026),
            "owner": f"equipe-carteira-{seg_name}",
            "tags": ["carteira", seg_name, "fato", "segmento"],
            "columns": [
                {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
                for c in cols
            ],
            "column_groups": {},
        }

        table = generate_metadata_quality(table, "comercial", f"carteira_{seg_name}")
        tables.append(table)

    # Consolidated table
    consolidated_cols = [
        ("sk_carteira_consolidada", "BIGINT", "Chave substituta consolidada", True),
        ("sk_cliente", "BIGINT", "Chave do cliente", False),
        ("dt_referencia", "DATE", "Data de referencia", False),
        ("vl_saldo_carteira", "DECIMAL(15,2)", "Saldo total da carteira", False),
        ("vl_rendimento", "DECIMAL(15,2)", "Rendimento total", False),
        ("nr_produtos_contratados", "INTEGER", "Total de produtos", False),
        ("cd_segmento", "VARCHAR(50)", "Segmento: varejo/atacado/privado", False),
        ("vl_ticket_medio", "DECIMAL(15,2)", "Ticket medio geral", False),
        ("nr_dias_relacionamento", "INTEGER", "Dias de relacionamento", False),
        ("fl_churn_risco", "BOOLEAN", "Risco de churn", False),
        ("vl_saldo_varejo", "DECIMAL(15,2)", "Saldo segmento varejo", False),
        ("vl_saldo_atacado", "DECIMAL(15,2)", "Saldo segmento atacado", False),
        ("vl_saldo_privado", "DECIMAL(15,2)", "Saldo segmento privado", False),
    ]

    consolidated = {
        "table_id": "db_comercial_fct_carteira_consolidada",
        "table_name": "fct_carteira_consolidada",
        "database": "db_comercial",
        "schema_name": "comercial",
        "description": "Fato de carteira consolidada - une varejo, atacado e privado. Visao completa do cliente.",
        "table_type": "SOR",
        "is_golden_source": True,
        "business_domain": "comercial",
        "quality_pct": round(random.uniform(90, 96), 1),
        "access_count": random.randint(8000, 15000),
        "update_frequency": "D-2",
        "last_updated": random_date(2025, 2026),
        "owner": "equipe-carteira-consolidada",
        "tags": ["carteira", "consolidado", "fato", "visao_completa"],
        "columns": [
            {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
            for c in consolidated_cols
        ],
        "column_groups": {},
    }
    tables.append(consolidated)

    return tables


def generate_timeliness_variant_tables(domain_data: dict, base_id: int) -> list:
    """Generate tables with same concept but different timeliness."""
    tables = []
    freqs = [
        ("D-0", "tempo_real", 85.0, False),
        ("D-1", "diario", 97.0, True),
        ("D-30", "mensal_contabil", 99.5, True),
    ]

    for freq, suffix, quality, golden in freqs:
        cols = [
            ("sk_saldo", "BIGINT", "Chave substituta", True),
            ("sk_cliente", "BIGINT", "Chave do cliente", False),
            ("dt_referencia", "DATE", "Data de referencia", False),
            ("vl_saldo", "DECIMAL(15,2)", "Saldo do cliente", False),
            ("vl_saldo_medio", "DECIMAL(15,2)", "Saldo medio do periodo", False),
            ("vl_saldo_minimo", "DECIMAL(15,2)", "Saldo minimo do periodo", False),
            ("vl_saldo_maximo", "DECIMAL(15,2)", "Saldo maximo do periodo", False),
            ("nr_movimentacoes", "INTEGER", "Numero de movimentacoes", False),
            ("vl_total_creditos", "DECIMAL(15,2)", "Total de creditos", False),
            ("vl_total_debitos", "DECIMAL(15,2)", "Total de debitos", False),
        ]

        table = {
            "table_id": f"db_financeiro_fct_saldo_{suffix}",
            "table_name": f"fct_saldo_{suffix}",
            "database": "db_financeiro",
            "schema_name": "financeiro",
            "description": f"Fato de saldo - atualizacao {freq}. {'Tempo real, sem validacao completa' if freq == 'D-0' else 'Com validacao completa' if freq == 'D-1' else 'Com ajustes contabeis'}.",
            "table_type": "SOR",
            "is_golden_source": golden,
            "business_domain": "financeiro",
            "quality_pct": quality,
            "access_count": random.randint(5000, 25000),
            "update_frequency": freq,
            "last_updated": random_date(2025, 2026),
            "owner": "equipe-saldos",
            "tags": ["saldo", "financeiro", freq],
            "columns": [
                {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
                for c in cols
            ],
            "column_groups": {},
        }
        tables.append(table)

    return tables


def generate_near_duplicate_tables(domain_data: dict, base_id: int) -> list:
    """Generate nearly identical tables with one column difference."""
    base_cols = [
        ("sk_venda_detalhada", "BIGINT", "Chave substituta", True),
        ("sk_cliente", "BIGINT", "Chave do cliente", False),
        ("sk_produto", "BIGINT", "Chave do produto", False),
        ("sk_loja", "BIGINT", "Chave da loja", False),
        ("dt_venda", "DATE", "Data da venda", False),
        ("vl_venda_bruta", "DECIMAL(15,2)", "Valor bruto da venda", False),
        ("vl_venda_liquida", "DECIMAL(15,2)", "Valor liquido da venda", False),
        ("qt_itens", "INTEGER", "Quantidade de itens", False),
        ("cd_forma_pagto", "VARCHAR(50)", "Forma de pagamento", False),
        ("cd_canal", "VARCHAR(50)", "Canal de venda", False),
        ("sk_vendedor", "BIGINT", "Chave do vendedor", False),
        ("vl_comissao", "DECIMAL(15,2)", "Valor da comissao", False),
    ]

    tables = []

    # Detailed version (has desconto column)
    detailed_cols = list(base_cols)
    detailed_cols.insert(7, ("vl_desconto", "DECIMAL(15,2)", "Valor do desconto aplicado", False))

    detailed = {
        "table_id": "db_comercial_fct_vendas_detalhada",
        "table_name": "fct_vendas_detalhada",
        "database": "db_comercial",
        "schema_name": "vendas",
        "description": "Fato de vendas detalhada com informacoes de desconto. 49 colunas no total.",
        "table_type": "SOR",
        "is_golden_source": True,
        "business_domain": "comercial",
        "quality_pct": 97.2,
        "access_count": 18500,
        "update_frequency": "D-1",
        "last_updated": random_date(2025, 2026),
        "owner": "equipe-vendas",
        "tags": ["vendas", "fato", "detalhada"],
        "columns": [
            {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
            for c in detailed_cols
        ],
        "column_groups": {},
    }
    tables.append(detailed)

    # Summary version (no desconto column)
    summary = {
        "table_id": "db_comercial_fct_vendas_resumida",
        "table_name": "fct_vendas_resumida",
        "database": "db_comercial",
        "schema_name": "vendas",
        "description": "Fato de vendas resumida. Versao simplificada sem desconto.",
        "table_type": "SOT",
        "is_golden_source": False,
        "business_domain": "comercial",
        "quality_pct": 96.8,
        "access_count": 12000,
        "update_frequency": "D-1",
        "last_updated": random_date(2025, 2026),
        "owner": "equipe-vendas",
        "tags": ["vendas", "fato", "resumida"],
        "columns": [
            {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
            for c in base_cols
        ],
        "column_groups": {},
    }
    tables.append(summary)

    return tables


def generate_cross_domain_tables() -> list:
    """Generate same concept tables across different domains."""
    tables = []

    # Cliente in comercial domain
    cols_comercial = [
        ("sk_cliente", "BIGINT", "Chave substituta do cliente", True),
        ("cpf_cliente", "VARCHAR(11)", "CPF do cliente", False),
        ("nm_cliente", "VARCHAR(200)", "Nome completo do cliente", False),
        ("email_cliente", "VARCHAR(150)", "Email para contato comercial", False),
        ("cd_segmento", "VARCHAR(50)", "Segmento comercial", False),
        ("vl_potencial_compra", "DECIMAL(15,2)", "Potencial de compra estimado", False),
        ("nr_churn_risk", "DECIMAL(5,4)", "Risco de churn", False),
        ("vl_lifetime_value", "DECIMAL(15,2)", "Lifetime value do cliente", False),
        ("dt_ultima_compra", "DATE", "Data da ultima compra", False),
        ("nr_compras_12m", "INTEGER", "Compras nos ultimos 12 meses", False),
    ]

    tables.append({
        "table_id": "db_comercial_dim_cliente",
        "table_name": "dim_cliente",
        "database": "db_comercial",
        "schema_name": "comercial",
        "description": "Dimensao de clientes com dados comerciais: segmento, potencial de compra, churn risk, LTV.",
        "table_type": "SOR",
        "is_golden_source": True,
        "business_domain": "comercial",
        "quality_pct": 97.5,
        "access_count": 15420,
        "update_frequency": "D-1",
        "last_updated": random_date(2025, 2026),
        "owner": "equipe-comercial",
        "tags": ["cliente", "dimensao", "comercial"],
        "columns": [
            {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
            for c in cols_comercial
        ],
        "column_groups": {},
    })

    # Cliente in risco domain
    cols_risco = [
        ("sk_cliente_risco", "BIGINT", "Chave substituta", True),
        ("sk_cliente", "BIGINT", "Chave do cliente (FK comercial)", False),
        ("cpf_cliente", "VARCHAR(11)", "CPF do cliente", False),
        ("nm_cliente", "VARCHAR(200)", "Nome completo", False),
        ("cd_rating_interno", "VARCHAR(10)", "Rating interno de risco", False),
        ("vl_pd_12m", "DECIMAL(8,6)", "Probabilidade de default 12m", False),
        ("vl_lgd", "DECIMAL(5,4)", "Loss given default", False),
        ("vl_ead", "DECIMAL(15,2)", "Exposure at default", False),
        ("vl_limite_exposicao", "DECIMAL(15,2)", "Limite de exposicao", False),
        ("nr_dias_atraso", "INTEGER", "Dias em atraso", False),
        ("fl_inadimplente", "BOOLEAN", "Indicador de inadimplencia", False),
        ("vl_garantias", "DECIMAL(15,2)", "Total de garantias", False),
    ]

    tables.append({
        "table_id": "db_risco_dim_cliente_risco",
        "table_name": "dim_cliente_risco",
        "database": "db_risco",
        "schema_name": "risco",
        "description": "Dimensao de clientes com dados de risco: rating, PD, LGD, EAD, inadimplencia.",
        "table_type": "SOR",
        "is_golden_source": True,
        "business_domain": "risco",
        "quality_pct": 99.1,
        "access_count": 8340,
        "update_frequency": "D-1",
        "last_updated": random_date(2025, 2026),
        "owner": "equipe-risco",
        "tags": ["cliente", "dimensao", "risco"],
        "columns": [
            {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
            for c in cols_risco
        ],
        "column_groups": {},
    })

    # Cliente in marketing domain
    cols_mkt = [
        ("sk_cliente_mkt", "BIGINT", "Chave substituta", True),
        ("sk_cliente", "BIGINT", "Chave do cliente (FK comercial)", False),
        ("cpf_cliente", "VARCHAR(11)", "CPF do cliente", False),
        ("nm_cliente", "VARCHAR(200)", "Nome completo", False),
        ("email_cliente", "VARCHAR(150)", "Email para marketing", False),
        ("cd_canal_preferido", "VARCHAR(50)", "Canal de comunicacao preferido", False),
        ("nr_campanhas_recebidas_3m", "INTEGER", "Campanhas recebidas 3m", False),
        ("nr_campanhas_convertidas_3m", "INTEGER", "Campanhas convertidas 3m", False),
        ("pc_engajamento", "DECIMAL(5,2)", "Taxa de engajamento", False),
        ("cd_perfil_consumo", "VARCHAR(50)", "Perfil de consumo", False),
        ("dt_ultima_interacao", "DATE", "Ultima interacao com marketing", False),
        ("fl_opt_in_email", "BOOLEAN", "Opt-in para email marketing", False),
        ("fl_opt_in_sms", "BOOLEAN", "Opt-in para SMS marketing", False),
    ]

    tables.append({
        "table_id": "db_marketing_dim_cliente_marketing",
        "table_name": "dim_cliente_marketing",
        "database": "db_marketing",
        "schema_name": "marketing",
        "description": "Dimensao de clientes com dados de marketing: campanhas, engajamento, canal preferido, opt-ins.",
        "table_type": "SOT",
        "is_golden_source": False,
        "business_domain": "comercial",
        "quality_pct": 94.3,
        "access_count": 6200,
        "update_frequency": "D-1",
        "last_updated": random_date(2025, 2026),
        "owner": "equipe-marketing",
        "tags": ["cliente", "dimensao", "marketing"],
        "columns": [
            {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
            for c in cols_mkt
        ],
        "column_groups": {},
    })

    return tables


# ============================================================
# MAIN GENERATION
# ============================================================

def generate_tables() -> list[dict]:
    """Generate 10K tables with full variability."""
    all_tables: list[dict] = []
    table_id_counter = 0

    # 1. Generate special scenario tables first (~200 tables)
    print("Generating special scenario tables...")

    # Partial portfolio tables
    for t in generate_partial_carteira_tables({}, table_id_counter):
        all_tables.append(t)
        table_id_counter += 1

    # Timeliness variant tables
    for t in generate_timeliness_variant_tables({}, table_id_counter):
        all_tables.append(t)
        table_id_counter += 1

    # Near duplicate tables
    for t in generate_near_duplicate_tables({}, table_id_counter):
        all_tables.append(t)
        table_id_counter += 1

    # Cross-domain tables
    for t in generate_cross_domain_tables():
        all_tables.append(t)
        table_id_counter += 1

    print(f"  Special scenarios: {len(all_tables)} tables")

    # 2. Generate bulk tables to reach 10K
    remaining = NUM_TABLES - len(all_tables)
    print(f"Generating {remaining} bulk tables...")

    domain_list = list(DOMAINS.keys())
    domain_weights = [0.30, 0.25, 0.15, 0.12, 0.10, 0.08]  # comercial, financeiro, risco, cadastro, operacional, rh

    for i in range(remaining):
        domain_name = random.choices(domain_list, weights=domain_weights, k=1)[0]
        domain = DOMAINS[domain_name]

        db = random.choice(domain["databases"])
        schema = random.choice(domain["schemas"])
        prefix = random.choice(domain["table_prefixes"])
        entity = random.choice(domain["entities"])

        table_name = f"{prefix}_{entity}"
        table_id = f"{db}_{table_name}"

        # Check for duplicates and add variant suffix
        existing_ids = {t["table_id"] for t in all_tables}
        variant = 0
        while table_id in existing_ids:
            variant += 1
            table_name = f"{prefix}_{entity}_{variant:02d}"
            table_id = f"{db}_{table_name}"

        # Get column template or generate generic
        col_template = domain["column_templates"].get(entity)
        if col_template:
            base_cols = list(col_template)
        else:
            # Generate generic columns
            base_cols = [
                (f"sk_{entity}", "BIGINT", f"Chave substituta de {entity}", True),
                (f"cd_{entity}", "VARCHAR(50)", f"Codigo de {entity}", False),
                (f"nm_{entity}", "VARCHAR(200)", f"Nome de {entity}", False),
                (f"dt_criacao", "TIMESTAMP", "Data de criacao", False),
                (f"st_ativo", "BOOLEAN", "Status ativo", False),
            ]

        # Add extra columns for wide tables (simulate 500+ column tables)
        target_cols = len(base_cols)
        r = random.random()
        if r < 0.02:
            target_cols = random.randint(400, 550)  # Very wide tables (2%)
        elif r < 0.10:
            target_cols = random.randint(100, 200)  # Wide tables (8%)
        elif r < 0.30:
            target_cols = random.randint(30, 80)  # Medium tables (20%)
        else:
            target_cols = random.randint(8, 30)  # Normal tables (70%)

        extra_cols = generate_extra_columns(base_cols, target_cols)
        all_cols = base_cols + extra_cols

        # Shuffle columns slightly (simulate real-world disorder)
        if len(all_cols) > 10:
            # Keep PK first, shuffle rest
            pk_cols = [c for c in all_cols if c[3]]
            non_pk = [c for c in all_cols if not c[3]]
            random.shuffle(non_pk)
            all_cols = pk_cols + non_pk

        table = {
            "table_id": table_id,
            "table_name": table_name,
            "database": db,
            "schema_name": schema,
            "description": "",  # Will be filled by quality function
            "table_type": weighted_choice(TABLE_TYPE_WEIGHTS),
            "is_golden_source": random.random() < 0.25,
            "business_domain": domain_name,
            "quality_pct": generate_quality(),
            "access_count": random.randint(0, 50000),
            "update_frequency": random.choice(UPDATE_FREQ_WEIGHTS),
            "last_updated": random_date(2024, 2026),
            "owner": f"equipe-{domain_name}",
            "tags": [entity, prefix, domain_name],
            "columns": [
                {"name": c[0], "description": c[2], "data_type": c[1], "is_primary_key": c[3]}
                for c in all_cols
            ],
            "column_groups": {},
        }

        # Apply metadata quality variability
        table = generate_metadata_quality(table, domain_name, entity)

        # Add column groups for wide tables
        if len(all_cols) >= 100:
            group_names = ["identificadores", "dados_cadastrais", "valores", "datas", "status", "outros"]
            cols_per_group = max(1, len(all_cols) // len(group_names))
            groups = {}
            col_idx = 0
            for gn in group_names:
                group_cols = []
                for _ in range(cols_per_group):
                    if col_idx < len(all_cols):
                        group_cols.append(all_cols[col_idx][0])
                        col_idx += 1
                if group_cols:
                    groups[gn] = group_cols
            if col_idx < len(all_cols):
                groups["restante"] = [c[0] for c in all_cols[col_idx:]]
            table["column_groups"] = groups

        all_tables.append(table)

        if (i + 1) % 2000 == 0:
            print(f"  Generated {i + 1}/{remaining} bulk tables...")

    print(f"\nTotal tables generated: {len(all_tables)}")
    return all_tables


def generate_validated_searches(tables: list[dict]) -> list[dict]:
    """Generate validated searches table."""
    searches = []
    queries = [
        ("dados de churn de clientes", "db_comercial_fct_churn", "both", 15),
        ("tabela de clientes com CPF", "db_cadastro_pessoa_fisica", "both", 23),
        ("transacoes financeiras", "db_financeiro_fct_transacao", "producer", 8),
        ("score de credito", "db_financeiro_dim_score_credito", "both", 12),
        ("carteira de investimentos", "db_comercial_fct_carteira_consolidada", "consumer", 6),
        ("dados cadastrais completos", "db_cadastro_pessoa_fisica", "both", 19),
        ("inadimplencia de clientes", "db_risco_dim_cliente_risco", "producer", 10),
        ("vendas por canal", "db_comercial_fct_vendas_detalhada", "both", 14),
        ("folha de pagamento", "db_rh_fct_folha_pagamento", "consumer", 5),
        ("log de acessos ao sistema", "db_operacional_log_acesso", "producer", 7),
        ("produtos mais vendidos", "db_comercial_agg_produtos_vendidos", "both", 11),
        ("garantias ativas", "db_risco_dim_garantia", "producer", 4),
        ("campanhas de marketing", "db_marketing_dim_campanha", "consumer", 9),
        ("emprestimos em atraso", "db_financeiro_fct_emprestimo", "both", 13),
        ("endereco de clientes", "db_cadastro_dim_endereco", "both", 16),
    ]

    for i, (query, table_id, vby, count) in enumerate(queries):
        searches.append({
            "id": i + 1,
            "search_query": query,
            "search_query_embedding": [],  # Will be filled during ingestion
            "recommended_table_id": table_id,
            "validation_status": "validated",
            "validated_by": vby,
            "validator_name": f"Validador {i+1}",
            "validation_count": count,
            "rejection_count": random.randint(0, 3),
            "validated_at": random_date(2025, 2026),
            "created_at": random_date(2024, 2025),
            "is_stale": random.random() < 0.15,
            "alternative_tables": [],
            "notes": f"Busca validada para '{query}'",
            "business_context": f"Contexto de negocio para {query}",
        })

    return searches


def generate_product_mappings(tables: list[dict]) -> list[dict]:
    """Generate product-to-data mappings table."""
    mappings = [
        (1, "Score de Credito", "risco", "Produto de scoring para aprovacao de emprestimos",
         "Dados cadastrais do cliente", "db_cadastro_pessoa_fisica", 1,
         "Golden source com todos os campos cadastrais"),
        (2, "Score de Credito", "risco", "Produto de scoring para aprovacao de emprestimos",
         "Historico de transacoes", "db_financeiro_fct_transacao", 1,
         "SOR com D-1 e 50+ colunas"),
        (3, "Score de Credito", "risco", "Produto de scoring para aprovacao de emprestimos",
         "Score historico", "db_financeiro_dim_score_credito", 1,
         "Tabela do proprio produto"),
        (4, "Score de Credito", "risco", "Produto de scoring para aprovacao de emprestimos",
         "Garantias ativas", "db_risco_dim_garantia", 2,
         "SOT com qualidade 95%"),
        (5, "Score de Credito", "risco", "Produto de scoring para aprovacao de emprestimos",
         "Inadimplencia", "db_financeiro_fct_emprestimo", 2,
         "Dados de inadimplencia atualizados"),
        (6, "Marketing Digital", "comercial", "Campanhas de marketing digital e automacao",
         "Dados de clientes para segmentacao", "db_comercial_dim_cliente", 1,
         "Visao comercial completa do cliente"),
        (7, "Marketing Digital", "comercial", "Campanhas de marketing digital e automacao",
         "Historico de campanhas", "db_marketing_dim_campanha", 1,
         "Todas as campanhas e resultados"),
        (8, "Marketing Digital", "comercial", "Campanhas de marketing digital e automacao",
         "Engajamento de clientes", "db_marketing_dim_cliente_marketing", 1,
         "Dados de engajamento e opt-ins"),
        (9, "Relatorio Regulamentar", "risco", "Relatorios para orgaos reguladores",
         "Dados de risco consolidados", "db_risco_dim_cliente_risco", 1,
         "Golden source para regulacao"),
        (10, "Relatorio Regulamentar", "risco", "Relatorios para orgaos reguladores",
         "Exposicao ao risco", "db_risco_fct_exposicao", 1,
         "EAD, PD, LGD atualizados"),
        (11, "Folha de Pagamento", "rh", "Processamento de folha mensal",
         "Dados de funcionarios", "db_rh_dim_funcionario", 1,
         "Cadastro completo de funcionarios"),
        (12, "Folha de Pagamento", "rh", "Processamento de folha mensal",
         "Registro de ponto", "db_operacional_fct_ponto", 2,
         "Horas trabalhadas e extras"),
    ]

    result = []
    for m in mappings:
        result.append({
            "id": m[0],
            "product_name": m[1],
            "product_domain": m[2],
            "product_description": m[3],
            "product_embedding": [],
            "required_data_concept": m[4],
            "required_data_embedding": [],
            "best_table_id": m[5],
            "best_table_reason": m[7],
            "table_priority": m[6],
            "validation_status": "validated",
            "validated_by": f"Produtor {m[0]}",
            "validated_at": random_date(2025, 2026),
            "is_stale": random.random() < 0.1,
            "fallback_table_id": "",
            "notes": f"Mapeamento para produto '{m[1]}'",
        })

    return result


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  Generating 10K test tables for Data Catalog Agent")
    print("=" * 60)
    print()

    tables = generate_tables()

    # Save tables
    tables_file = os.path.join(OUTPUT_DIR, "tables.json")
    with open(tables_file, "w", encoding="utf-8") as f:
        json.dump(tables, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(tables)} tables to {tables_file}")

    # Save validated searches
    searches = generate_validated_searches(tables)
    searches_file = os.path.join(OUTPUT_DIR, "validated_searches.json")
    with open(searches_file, "w", encoding="utf-8") as f:
        json.dump(searches, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(searches)} validated searches to {searches_file}")

    # Save product mappings
    products = generate_product_mappings(tables)
    products_file = os.path.join(OUTPUT_DIR, "product_mappings.json")
    with open(products_file, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(products)} product mappings to {products_file}")

    # Print statistics
    print("\n" + "=" * 60)
    print("  Statistics")
    print("=" * 60)

    domains = {}
    types = {}
    golden_count = 0
    total_cols = 0
    wide_tables = 0
    no_desc_tables = 0
    no_col_desc_tables = 0

    for t in tables:
        d = t["business_domain"]
        domains[d] = domains.get(d, 0) + 1
        tt = t["table_type"]
        types[tt] = types.get(tt, 0) + 1
        if t["is_golden_source"]:
            golden_count += 1
        total_cols += len(t["columns"])
        if len(t["columns"]) >= 100:
            wide_tables += 1
        if not t["description"]:
            no_desc_tables += 1
        no_desc_cols = sum(1 for c in t["columns"] if not c["description"])
        if no_desc_cols > len(t["columns"]) * 0.5:
            no_col_desc_tables += 1

    print(f"\nTotal tables: {len(tables)}")
    print(f"Total columns: {total_cols:,}")
    print(f"Avg columns per table: {total_cols / len(tables):.1f}")
    print(f"Wide tables (100+ cols): {wide_tables}")
    print(f"Golden source: {golden_count} ({golden_count/len(tables)*100:.1f}%)")
    print(f"\nTables without description: {no_desc_tables} ({no_desc_tables/len(tables)*100:.1f}%)")
    print(f"Tables with >50% columns without description: {no_col_desc_tables}")

    print(f"\nBy domain:")
    for d, c in sorted(domains.items(), key=lambda x: -x[1]):
        print(f"  {d}: {c} ({c/len(tables)*100:.1f}%)")

    print(f"\nBy type:")
    for tt, c in sorted(types.items(), key=lambda x: -x[1]):
        print(f"  {tt}: {c} ({c/len(tables)*100:.1f}%)")

    freqs = {}
    for t in tables:
        f = t["update_frequency"]
        freqs[f] = freqs.get(f, 0) + 1
    print(f"\nBy update frequency:")
    for f, c in sorted(freqs.items()):
        print(f"  {f}: {c} ({c/len(tables)*100:.1f}%)")

    print("\n" + "=" * 60)
    print("  Done!")
    print("=" * 60)
