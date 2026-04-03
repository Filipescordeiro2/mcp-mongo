"""
BaseRepository — encapsula chamadas Motor, retorna dicts tipados.
Todos os repositórios de domínio estendem esta classe.
"""

from __future__ import annotations

import logging
from typing import Any

from bson import ObjectId

from mcp_mongo.database import get_db

logger = logging.getLogger(__name__)

Doc = dict[str, Any]


def _serialize(obj: Any) -> Any:
    """Converte tipos BSON não-serializáveis para tipos Python nativos."""
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize(v) for v in obj]
    return obj


class BaseRepository:
    def __init__(self) -> None:
        self._db = get_db()

    def _collection(self, db: str, collection: str) -> Any:
        return self._db.get_collection(db, collection)

    def _database(self, db: str) -> Any:
        return self._db.get_database(db)

    async def find_many(
        self,
        db: str,
        collection: str,
        filter: Doc | None = None,
        projection: Doc | None = None,
        sort: list[tuple[str, int]] | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> list[Doc]:
        coll = self._collection(db, collection)
        cursor = coll.find(filter or {}, projection or {})
        if sort:
            cursor = cursor.sort(sort)
        cursor = cursor.skip(skip).limit(limit)
        docs = await cursor.to_list(length=limit)
        return [_serialize(d) for d in docs]

    async def find_one(
        self,
        db: str,
        collection: str,
        filter: Doc | None = None,
        projection: Doc | None = None,
    ) -> Doc | None:
        coll = self._collection(db, collection)
        doc = await coll.find_one(filter or {}, projection or {})
        return _serialize(doc) if doc else None

    async def aggregate(
        self,
        db: str,
        collection: str,
        pipeline: list[Doc],
    ) -> list[Doc]:
        coll = self._collection(db, collection)
        cursor = coll.aggregate(pipeline)
        docs = await cursor.to_list(length=None)
        return [_serialize(d) for d in docs]

    async def count_documents(
        self, db: str, collection: str, filter: Doc | None = None
    ) -> int:
        coll = self._collection(db, collection)
        return await coll.count_documents(filter or {})

    async def insert_one(self, db: str, collection: str, document: Doc) -> str:
        coll = self._collection(db, collection)
        result = await coll.insert_one(document)
        return str(result.inserted_id)

    async def insert_many(
        self, db: str, collection: str, documents: list[Doc]
    ) -> list[str]:
        coll = self._collection(db, collection)
        result = await coll.insert_many(documents)
        return [str(oid) for oid in result.inserted_ids]

    async def update_many(
        self,
        db: str,
        collection: str,
        filter: Doc,
        update: Doc,
        upsert: bool = False,
    ) -> dict[str, Any]:
        coll = self._collection(db, collection)
        result = await coll.update_many(filter, update, upsert=upsert)
        return {
            "matched_count": result.matched_count,
            "modified_count": result.modified_count,
            "upserted_id": str(result.upserted_id) if result.upserted_id else None,
        }

    async def delete_many(
        self, db: str, collection: str, filter: Doc
    ) -> int:
        coll = self._collection(db, collection)
        result = await coll.delete_many(filter)
        return result.deleted_count

    async def run_command(self, db: str, command: Doc) -> Doc:
        database = self._database(db)
        result = await database.command(command)
        return _serialize(result)
