"""
MCP Resources — expõe metadata de schema como recursos legíveis.
Padrão URI: mongo://db/{database}/collections
             mongo://db/{database}/collection/{collection}
"""

from __future__ import annotations

import json
import logging

from mcp.server.fastmcp import FastMCP

from mcp_mongo.repositories import SchemaRepository

logger = logging.getLogger(__name__)


def register_schema_resources(mcp: FastMCP) -> None:
    repo = SchemaRepository()

    @mcp.resource("mongo://databases")
    async def databases_resource() -> str:
        """Todos os databases não-sistema disponíveis neste servidor MongoDB."""
        rows = await repo.list_databases()
        return json.dumps(rows, default=str, indent=2)

    @mcp.resource("mongo://db/{database}/collections")
    async def collections_resource(database: str) -> str:
        """Collections do database especificado."""
        rows = await repo.list_collections(database)
        return json.dumps(rows, default=str, indent=2)

    @mcp.resource("mongo://db/{database}/collection/{collection}")
    async def collection_resource(database: str, collection: str) -> str:
        """Schema inferido, índices e estatísticas de uma collection específica."""
        schema = await repo.describe_collection(database, collection)
        indexes = await repo.list_indexes(database, collection)
        stats = await repo.get_collection_stats(database, collection)
        return json.dumps(
            {
                "schema": schema,
                "indexes": indexes,
                "stats": stats,
            },
            default=str,
            indent=2,
        )
