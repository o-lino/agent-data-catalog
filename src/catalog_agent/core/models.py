"""Pydantic models for all domain entities in the Data Catalog Agent."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class TableType(str, Enum):
    """Types of tables in the Data Mesh."""

    SOR = "SOR"
    SOT = "SOT"
    SPEC = "SPEC"


class ValidationStatus(str, Enum):
    """Status of a validated search or product mapping."""

    VALIDATED = "validated"
    PENDING = "pending"
    REJECTED = "rejected"


class ValidatedBy(str, Enum):
    """Who validated a search or mapping."""

    PRODUCER = "producer"
    CONSUMER = "consumer"
    BOTH = "both"


class Column(BaseModel):
    """Represents a single column in a table."""

    name: str
    description: str = ""
    data_type: str = ""
    is_primary_key: bool = False


class SearchResult(BaseModel):
    """A single search result with scoring breakdown."""

    table_id: str
    table_name: str
    database: str
    schema_name: str = ""
    description: str = ""
    table_type: str = ""
    is_golden_source: bool = False
    business_domain: str = ""
    quality_pct: float = 0.0
    access_count: int = 0
    update_frequency: str = ""
    last_updated: str = ""
    owner: str = ""
    tags: list[str] = Field(default_factory=list)
    columns: list[Column] = Field(default_factory=list)
    column_groups: dict[str, list[str]] = Field(default_factory=dict)

    score: float = 0.0
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    confidence: float = 0.0
    evidence: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    """Final response from the ReAct agent."""

    query: str
    results: list[SearchResult] = Field(default_factory=list)
    confidence: float = 0.0
    justification: str = ""
    iterations_used: int = 0
    tokens_used: int = 0
    tools_called: list[str] = Field(default_factory=list)
    ambiguity_detected: bool = False
    ambiguity_message: str = ""
    portfolio_analysis: str = ""


class Table(BaseModel):
    """Main table entity with all metadata from the Data Mesh."""

    table_id: str
    table_name: str
    database: str
    schema_name: str = ""
    description: str = ""
    table_type: TableType | str = TableType.SOR
    is_golden_source: bool = False
    business_domain: str = ""
    quality_pct: float = 0.0
    access_count: int = 0
    update_frequency: str = ""
    last_updated: str = ""
    owner: str = ""
    tags: list[str] = Field(default_factory=list)
    columns: list[Column] = Field(default_factory=list)
    column_groups: dict[str, list[str]] = Field(default_factory=dict)

    table_embedding: list[float] = Field(default_factory=list)
    column_embeddings: dict[str, list[float]] = Field(default_factory=dict)
    column_group_embeddings: dict[str, list[float]] = Field(default_factory=dict)


class AlternativeTable(BaseModel):
    """Alternative table recommendation from validated searches."""

    table_id: str
    reason: str = ""
    votes: int = 0


class ValidatedSearch(BaseModel):
    """A previously validated search query and its recommended table."""

    id: int = 0
    search_query: str
    search_query_embedding: list[float] = Field(default_factory=list)
    recommended_table_id: str
    validation_status: ValidationStatus | str = ValidationStatus.VALIDATED
    validated_by: ValidatedBy | str = ValidatedBy.BOTH
    validator_name: str = ""
    validation_count: int = 0
    rejection_count: int = 0
    validated_at: str = ""
    created_at: str = ""
    is_stale: bool = False
    alternative_tables: list[AlternativeTable] = Field(default_factory=list)
    notes: str = ""
    business_context: str = ""


class ProductDataMapping(BaseModel):
    """Mapping between a data product and its recommended tables."""

    id: int = 0
    product_name: str
    product_domain: str = ""
    product_description: str = ""
    product_embedding: list[float] = Field(default_factory=list)
    required_data_concept: str
    required_data_embedding: list[float] = Field(default_factory=list)
    best_table_id: str
    best_table_reason: str = ""
    table_priority: int = 1
    validation_status: ValidationStatus | str = ValidationStatus.VALIDATED
    validated_by: str = ""
    validated_at: str = ""
    is_stale: bool = False
    fallback_table_id: str = ""
    notes: str = ""


class RetrievalLog(BaseModel):
    """Log entry for a retrieval action during agent execution."""

    tool_name: str
    tool_input: dict[str, Any] = Field(default_factory=dict)
    result_summary: str = ""
    timestamp: str = ""
    tokens_used: int = 0


class TimelinessInfo(BaseModel):
    """Timeliness information for ranking."""

    update_frequency: str = ""
    freshness_score: float = 0.0
    query_timeliness_need: str = ""
    alignment_score: float = 0.0


class PortfolioAnalysis(BaseModel):
    """Analysis of partial vs consolidated table coverage."""

    consolidated_tables: list[SearchResult] = Field(default_factory=list)
    partial_tables: list[SearchResult] = Field(default_factory=list)
    coverage_percentage: float = 0.0
    recommendation: str = ""
    tradeoffs: list[str] = Field(default_factory=list)


class DomainGroup(BaseModel):
    """Results grouped by business domain."""

    domain: str
    tables: list[SearchResult] = Field(default_factory=list)
    description: str = ""


class QueryExpansion(BaseModel):
    """Expanded query variations."""

    original_query: str
    variations: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    technical_terms: list[str] = Field(default_factory=list)
