"""
QueryRepository — executa find/aggregate/writes com guardrails de segurança.
"""

from __future__ import annotations

from typing import Any

from mcp_mongo.config import get_settings
from mcp_mongo.repositories.base import BaseRepository, Doc


class QueryRepository(BaseRepository):
    def _guard_writes(self) -> None:
        if not get_settings().database.allow_writes:
            raise PermissionError(
                "Operações de escrita estão desabilitadas. "
                "Defina MONGODB_ALLOW_WRITES=true para habilitar."
            )

    # ── Leitura ──────────────────────────────────────────────────────────────

    async def run_find(
        self,
        db: str,
        collection: str,
        filter: Doc | None = None,
        projection: Doc | None = None,
        sort: list[tuple[str, int]] | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> list[Doc]:
        return await self.find_many(db, collection, filter, projection, sort, limit, skip)

    async def run_find_one(
        self,
        db: str,
        collection: str,
        filter: Doc | None = None,
        projection: Doc | None = None,
    ) -> Doc | None:
        return await self.find_one(db, collection, filter, projection)

    async def run_aggregate(
        self,
        db: str,
        collection: str,
        pipeline: list[Doc],
    ) -> list[Doc]:
        return await self.aggregate(db, collection, pipeline)

    async def run_count(
        self, db: str, collection: str, filter: Doc | None = None
    ) -> int:
        return await self.count_documents(db, collection, filter)

    # ── Escrita (requer MONGODB_ALLOW_WRITES=true) ────────────────────────────

    async def run_insert_one(self, db: str, collection: str, document: Doc) -> str:
        self._guard_writes()
        return await self.insert_one(db, collection, document)

    async def run_insert_many(
        self, db: str, collection: str, documents: list[Doc]
    ) -> list[str]:
        self._guard_writes()
        return await self.insert_many(db, collection, documents)

    async def run_update_many(
        self,
        db: str,
        collection: str,
        filter: Doc,
        update: Doc,
        upsert: bool = False,
    ) -> dict[str, Any]:
        self._guard_writes()
        return await self.update_many(db, collection, filter, update, upsert)

    async def run_delete_many(
        self, db: str, collection: str, filter: Doc
    ) -> int:
        self._guard_writes()
        return await self.delete_many(db, collection, filter)
