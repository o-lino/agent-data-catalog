"""Centralized configuration management with Pydantic validation."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


class EmbeddingConfig(BaseModel):
    """Configuration for embedding generation."""

    model: str = "gemini-embedding-001"
    dimensions: int = 768
    batch_size: int = 100
    normalize: bool = True
    table_level: bool = True
    column_level: bool = True
    column_group_level: bool = True


class AgentConfig(BaseModel):
    """Configuration for the ReAct agent."""

    model: str = "gemini-3.1-flash-lite-preview"
    max_iterations: int = 10
    max_token_budget: int = 128000
    temperature: float = 0.0


class HybridWeights(BaseModel):
    """Weights for the 13-component hybrid scoring."""

    semantic_table: float = 0.20
    semantic_column: float = 0.15
    semantic_group: float = 0.05
    keyword: float = 0.10
    quality: float = 0.06
    golden_source: float = 0.06
    access_popularity: float = 0.03
    filter_match: float = 0.03
    validation: float = 0.08
    product: float = 0.06
    domain: float = 0.06
    timeliness: float = 0.06
    coverage: float = 0.06


class SearchConfig(BaseModel):
    """Configuration for search behavior."""

    top_k: int = 5
    max_top_k: int = 50
    hybrid_weights: HybridWeights = Field(default_factory=HybridWeights)
    duplication_penalty: float = 0.05
    duplication_threshold: float = 0.95
    rrf_k: int = 60
    rerank_top_n: int = 50


class VectorStoreCollections(BaseModel):
    """Names of Qdrant collections."""

    tables: str = "catalog_tables"
    columns: str = "catalog_columns"
    column_groups: str = "catalog_col_groups"
    validated_searches: str = "validated_searches"
    products_data: str = "products_data"


class VectorStoreConfig(BaseModel):
    """Configuration for the Qdrant vector store."""

    provider: str = "qdrant"
    url: str = "http://localhost:6333"
    collections: VectorStoreCollections = Field(default_factory=VectorStoreCollections)
    distance: str = "cosine"


class DataMeshConfig(BaseModel):
    """Configuration for Data Mesh connection."""

    connection_type: str = "sql"
    connection_string: str = ""
    sample_data_dir: str = ""


class EnrichmentConfig(BaseModel):
    """Configuration for metadata enrichment."""

    llm_model: str = "gemini-3.1-flash-lite-preview"
    min_description_length: int = 50
    column_group_threshold: int = 100
    stale_threshold_days: int = 90


class AppConfig(BaseModel):
    """Top-level application configuration."""

    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    search: SearchConfig = Field(default_factory=SearchConfig)
    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    datamesh: DataMeshConfig = Field(default_factory=DataMeshConfig)
    enrichment: EnrichmentConfig = Field(default_factory=EnrichmentConfig)


def _load_yaml_config(path: str | Path) -> dict[str, Any]:
    """Load configuration from a YAML file.

    Args:
        path: Path to the YAML configuration file.

    Returns:
        Dictionary with configuration values.
    """
    config_path = Path(path)
    if not config_path.exists():
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _apply_env_overrides(config: dict[str, Any]) -> dict[str, Any]:
    """Override config values with environment variables.

    Args:
        config: Base configuration dictionary.

    Returns:
        Configuration dictionary with env overrides applied.
    """
    if os.getenv("GEMINI_API_KEY"):
        config.setdefault("agent", {})
    if os.getenv("QDRANT_URL"):
        config.setdefault("vector_store", {})["url"] = os.getenv("QDRANT_URL")
    if os.getenv("DATAMESH_CONNECTION_STRING"):
        config.setdefault("datamesh", {})["connection_string"] = os.getenv(
            "DATAMESH_CONNECTION_STRING"
        )
    if os.getenv("SAMPLE_DATA_DIR"):
        config.setdefault("datamesh", {})["sample_data_dir"] = os.getenv(
            "SAMPLE_DATA_DIR"
        )
    return config


@lru_cache
def load_config(config_path: str | Path | None = None) -> AppConfig:
    """Load application configuration from YAML and environment variables.

    Args:
        config_path: Optional path to YAML config file. Defaults to
            configs/default.yaml relative to project root.

    Returns:
        Validated AppConfig instance.
    """
    load_dotenv()

    if config_path is None:
        project_root = Path(__file__).resolve().parents[3]
        config_path = project_root / "configs" / "default.yaml"

    yaml_config = _load_yaml_config(config_path)
    yaml_config = _apply_env_overrides(yaml_config)

    return AppConfig(**yaml_config)
