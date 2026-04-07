"""Qdrant vector store operations for catalog data."""

from __future__ import annotations

import hashlib
import logging
from typing import Any, Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    Range,
    VectorParams,
)

logger = logging.getLogger(__name__)


class VectorStore:
    """Qdrant vector store for catalog data.

    Args:
        url: Qdrant server URL.
        api_key: Optional API key for authentication.
        tables_collection: Collection name for table-level embeddings.
        columns_collection: Collection name for column-level embeddings.
        column_groups_collection: Collection name for column group embeddings.
        validated_searches_collection: Collection name for validated searches.
        products_data_collection: Collection name for product mappings.
        distance: Distance metric (cosine or dot).
    """

    def __init__(
        self,
        url: str = "http://localhost:6333",
        api_key: str | None = None,
        tables_collection: str = "catalog_tables",
        columns_collection: str = "catalog_columns",
        column_groups_collection: str = "catalog_col_groups",
        validated_searches_collection: str = "validated_searches",
        products_data_collection: str = "products_data",
        distance: str = "cosine",
    ) -> None:
        self.url = url
        self.api_key = api_key
        self.tables_collection = tables_collection
        self.columns_collection = columns_collection
        self.column_groups_collection = column_groups_collection
        self.validated_searches_collection = validated_searches_collection
        self.products_data_collection = products_data_collection
        self.distance = Distance.COSINE if distance == "cosine" else Distance.DOT
        self.client = QdrantClient(url=url, api_key=api_key)



    def _to_qdrant_id(self, string_id: str) -> int:
        """Convert string ID to unsigned int for Qdrant."""
        return int(hashlib.md5(string_id.encode()).hexdigest(), 16) % (2**63)

    def search_tables(
        self,
        query_vector: list[float],
        top_k: int = 5,
        filters: dict | None = None,
    ) -> list[dict[str, Any]]:
        """Search tables by vector similarity."""
        query_filter = None
        if filters:
            conditions = []
            if "business_domain" in filters:
                conditions.append(FieldCondition(
                    key="business_domain",
                    match=MatchValue(value=filters["business_domain"]),
                ))
            if "table_type" in filters:
                conditions.append(FieldCondition(
                    key="table_type",
                    match=MatchValue(value=filters["table_type"]),
                ))
            if "is_golden_source" in filters:
                conditions.append(FieldCondition(
                    key="is_golden_source",
                    match=MatchValue(value=filters["is_golden_source"]),
                ))
            if "min_quality" in filters:
                conditions.append(FieldCondition(
                    key="quality_pct",
                    range=Range(gte=filters["min_quality"]),
                ))
            if conditions:
                query_filter = Filter(must=conditions)

        results = self.client.search(
            collection_name=self.tables_collection,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=top_k,
        )

        return [
            {"id": r.id, "score": r.score, "payload": r.payload}
            for r in results
        ]

    def search_validated(
        self, query_vector: list[float], top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Search validated searches by similarity."""
        results = self.client.search(
            collection_name=self.validated_searches_collection,
            query_vector=query_vector,
            limit=top_k,
        )
        return [
            {"id": r.id, "score": r.score, "payload": r.payload}
            for r in results
        ]

    def search_products(
        self, query_vector: list[float], top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Search product mappings by similarity."""
        results = self.client.search(
            collection_name=self.products_data_collection,
            query_vector=query_vector,
            limit=top_k,
        )
        return [
            {"id": r.id, "score": r.score, "payload": r.payload}
            for r in results
        ]

    def get_table_count(self) -> int:
        """Get number of indexed tables."""
        info = self.client.get_collection(self.tables_collection)
        return info.points_count

    def close(self) -> None:
        """Close connection."""
        self.client.close()
