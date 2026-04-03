"""
MCP Tools — introspecção de schema MongoDB.
"""

from __future__ import annotations

import json
import logging

from mcp.server.fastmcp import FastMCP

from mcp_mongo.repositories import SchemaRepository

logger = logging.getLogger(__name__)


def register_schema_tools(mcp: FastMCP) -> None:
    repo = SchemaRepository()

    @mcp.tool()
    async def list_databases() -> str:
        """Lista todos os databases não-sistema disponíveis no servidor MongoDB."""
        try:
            rows = await repo.list_databases()
            return json.dumps(rows, default=str, indent=2)
        except Exception as e:
            logger.exception("list_databases falhou")
            return f"[ERROR] {e}"

    @mcp.tool()
    async def list_collections(database: str) -> str:
        """
        Lista collections de um database.

        Args:
            database: Nome do database MongoDB.
        """
        try:
            rows = await repo.list_collections(database)
            return json.dumps(rows, default=str, indent=2)
        except Exception as e:
            logger.exception("list_collections falhou")
            return f"[ERROR] {e}"

    @mcp.tool()
    async def describe_collection(
        database: str, collection: str, sample_size: int = 100
    ) -> str:
        """
        Infere o esquema de uma collection via amostragem de documentos.
        Retorna campos, tipos dominantes e frequência de presença.

        Args:
            database:    Nome do database MongoDB.
            collection:  Nome da collection.
            sample_size: Número de documentos a amostrar. Padrão: 100.
        """
        try:
            rows = await repo.describe_collection(database, collection, sample_size)
            return json.dumps(rows, default=str, indent=2)
        except Exception as e:
            logger.exception("describe_collection falhou")
            return f"[ERROR] {e}"

    @mcp.tool()
    async def list_indexes(database: str, collection: str) -> str:
        """
        Lista os índices de uma collection, incluindo unicidade e campos cobertos.

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
        """
        try:
            rows = await repo.list_indexes(database, collection)
            return json.dumps(rows, default=str, indent=2)
        except Exception as e:
            logger.exception("list_indexes falhou")
            return f"[ERROR] {e}"

    @mcp.tool()
    async def get_collection_stats(database: str, collection: str) -> str:
        """
        Retorna estatísticas de uma collection: contagem de documentos,
        tamanho, tamanho médio de documento e informações de índices.

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
        """
        try:
            row = await repo.get_collection_stats(database, collection)
            return json.dumps(row, default=str, indent=2)
        except Exception as e:
            logger.exception("get_collection_stats falhou")
            return f"[ERROR] {e}"
