"""
SchemaRepository — introspecção de databases, collections e estrutura de documentos.

Equivalências com PostgreSQL:
  database   ↔  schema
  collection ↔  table
  campo doc  ↔  coluna
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from mcp_mongo.config import get_settings
from mcp_mongo.repositories.base import BaseRepository, Doc


def _infer_type(value: Any) -> str:
    """Converte um valor Python (pós-serialização BSON) para nome de tipo legível."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "string"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return type(value).__name__


def _collect_fields(
    doc: dict[str, Any],
    field_stats: dict[str, dict[str, Any]],
    prefix: str = "",
    total_docs: int = 1,
) -> None:
    """Percorre um documento recursivamente e acumula stats por campo."""
    for key, value in doc.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if full_key not in field_stats:
            field_stats[full_key] = {"types": defaultdict(int), "count": 0}
        field_stats[full_key]["count"] += 1
        field_stats[full_key]["types"][_infer_type(value)] += 1
        if isinstance(value, dict):
            _collect_fields(value, field_stats, prefix=full_key, total_docs=total_docs)


class SchemaRepository(BaseRepository):
    def _db_filter(self) -> list[str]:
        return get_settings().database.allowed_databases

    async def list_databases(self) -> list[Doc]:
        """Lista databases não-sistema disponíveis no servidor."""
        client = self._db.client
        names: list[str] = await client.list_database_names()
        allowed = self._db_filter()
        system_dbs = {"admin", "local", "config"}
        result = []
        for name in sorted(names):
            if name in system_dbs:
                continue
            if allowed and name not in allowed:
                continue
            result.append({"database": name})
        return result

    async def list_collections(self, db: str) -> list[Doc]:
        """Lista collections de um database com tipo e opções."""
        database = self._database(db)
        collections = await database.list_collections()
        result = []
        async for coll_info in collections:
            result.append({
                "collection": coll_info.get("name"),
                "type": coll_info.get("type", "collection"),
                "options": coll_info.get("options", {}),
            })
        return sorted(result, key=lambda x: x["collection"] or "")

    async def describe_collection(
        self, db: str, collection: str, sample_size: int = 100
    ) -> list[Doc]:
        """
        Infere o esquema de uma collection via amostragem de documentos.
        Retorna lista de campos com tipos observados e frequência.
        """
        pipeline = [{"$sample": {"size": sample_size}}]
        docs = await self.aggregate(db, collection, pipeline)

        if not docs:
            return []

        field_stats: dict[str, dict[str, Any]] = {}
        for doc in docs:
            _collect_fields(doc, field_stats, total_docs=len(docs))

        total = len(docs)
        rows = []
        for field, stats in sorted(field_stats.items()):
            types = dict(stats["types"])
            dominant_type = max(types, key=lambda t: types[t]) if types else "unknown"
            rows.append({
                "field": field,
                "dominant_type": dominant_type,
                "types_observed": types,
                "presence_pct": round(stats["count"] / total * 100, 1),
                "sample_count": stats["count"],
            })
        return rows

    async def list_indexes(self, db: str, collection: str) -> list[Doc]:
        """Lista índices de uma collection."""
        coll = self._collection(db, collection)
        cursor = coll.list_indexes()
        indexes = []
        async for idx in cursor:
            indexes.append({
                "name": idx.get("name"),
                "key": dict(idx.get("key", {})),
                "unique": idx.get("unique", False),
                "sparse": idx.get("sparse", False),
                "background": idx.get("background", False),
                "expireAfterSeconds": idx.get("expireAfterSeconds"),
            })
        return indexes

    async def get_collection_stats(self, db: str, collection: str) -> Doc:
        """
        Retorna estatísticas da collection via $collStats (MongoDB 3.6+).
        Inclui contagem de documentos, tamanho e informações de storage.
        """
        pipeline = [
            {
                "$collStats": {
                    "storageStats": {"scale": 1024},
                    "count": {},
                }
            }
        ]
        results = await self.aggregate(db, collection, pipeline)
        if not results:
            return {}

        stats = results[0]
        storage = stats.get("storageStats", {})
        return {
            "collection": collection,
            "database": db,
            "document_count": stats.get("count", storage.get("count")),
            "size_kb": storage.get("size"),
            "avg_document_size_bytes": storage.get("avgObjSize"),
            "storage_size_kb": storage.get("storageSize"),
            "index_count": storage.get("nindexes"),
            "total_index_size_kb": storage.get("totalIndexSize"),
        }
