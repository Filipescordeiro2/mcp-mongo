"""
MongoDB client manager — singleton pattern com Motor (async driver).
Fornece lifecycle gerenciado vinculado ao lifespan do servidor MCP.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection, AsyncIOMotorDatabase

from mcp_mongo.config import get_settings

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class DatabaseClient:
    """Wraps AsyncIOMotorClient com lifecycle management."""

    def __init__(self) -> None:
        self._client: AsyncIOMotorClient[Any] | None = None  # type: ignore[type-arg]

    async def connect(self) -> None:
        cfg = get_settings().database
        logger.info("Conectando ao MongoDB em %s", cfg.safe_uri)
        self._client = AsyncIOMotorClient(
            cfg.uri,
            minPoolSize=cfg.min_pool_size,
            maxPoolSize=cfg.max_pool_size,
            serverSelectionTimeoutMS=cfg.server_selection_timeout,
        )
        # Força a conexão para validar credenciais imediatamente
        await self._client.admin.command("ping")
        logger.info(
            "Conexão estabelecida (minPool=%s, maxPool=%s)",
            cfg.min_pool_size,
            cfg.max_pool_size,
        )

    async def disconnect(self) -> None:
        if self._client:
            self._client.close()
            logger.info("Conexão MongoDB encerrada")
            self._client = None

    @property
    def client(self) -> AsyncIOMotorClient[Any]:  # type: ignore[type-arg]
        if self._client is None:
            raise RuntimeError(
                "MongoDB client não inicializado. Chame connect() primeiro."
            )
        return self._client

    def get_database(self, name: str) -> AsyncIOMotorDatabase[Any]:  # type: ignore[type-arg]
        return self.client[name]

    def get_collection(
        self, db: str, collection: str
    ) -> AsyncIOMotorCollection[Any]:  # type: ignore[type-arg]
        return self.client[db][collection]


# Singleton de módulo
_db_client = DatabaseClient()


def get_db() -> DatabaseClient:
    return _db_client
