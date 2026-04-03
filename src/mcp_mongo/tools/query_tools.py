"""
MCP Tools — execução de queries e operações de escrita MongoDB.
Registrados na instância FastMCP do servidor.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

from mcp_mongo.repositories import QueryRepository

logger = logging.getLogger(__name__)


def register_query_tools(mcp: FastMCP) -> None:
    repo = QueryRepository()

    @mcp.tool()
    async def find(
        database: str,
        collection: str,
        filter: dict[str, Any] | None = None,
        projection: dict[str, Any] | None = None,
        sort: list[list[Any]] | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> str:
        """
        Executa um find() em uma collection e retorna os documentos como JSON.

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
            filter:     Filtro MongoDB (ex: {"status": "active"}). Padrão: {} (todos).
            projection: Campos a incluir/excluir (ex: {"name": 1, "_id": 0}).
            sort:       Lista de pares [campo, direção] (ex: [["age", -1], ["name", 1]]).
            limit:      Número máximo de documentos. Padrão: 100.
            skip:       Número de documentos a pular. Padrão: 0.

        Returns:
            JSON array de documentos.
        """
        try:
            sort_pairs = [tuple(p) for p in sort] if sort else None  # type: ignore[misc]
            docs = await repo.run_find(
                database, collection, filter, projection, sort_pairs, limit, skip
            )
            return json.dumps(docs, default=str, indent=2)
        except Exception as e:
            logger.exception("find() falhou")
            return f"[ERROR] {type(e).__name__}: {e}"

    @mcp.tool()
    async def find_one(
        database: str,
        collection: str,
        filter: dict[str, Any] | None = None,
        projection: dict[str, Any] | None = None,
    ) -> str:
        """
        Executa um find_one() e retorna o primeiro documento encontrado.

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
            filter:     Filtro MongoDB. Padrão: {} (qualquer documento).
            projection: Campos a incluir/excluir.

        Returns:
            JSON object do documento encontrado, ou null.
        """
        try:
            doc = await repo.run_find_one(database, collection, filter, projection)
            return json.dumps(doc, default=str, indent=2)
        except Exception as e:
            logger.exception("find_one() falhou")
            return f"[ERROR] {type(e).__name__}: {e}"

    @mcp.tool()
    async def aggregate(
        database: str,
        collection: str,
        pipeline: list[dict[str, Any]],
    ) -> str:
        """
        Executa um aggregation pipeline e retorna os resultados como JSON.

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
            pipeline:   Lista de estágios de agregação MongoDB
                        (ex: [{"$match": {"status": "A"}}, {"$group": {"_id": "$cust_id", "total": {"$sum": "$amount"}}}]).

        Returns:
            JSON array com os resultados da agregação.
        """
        try:
            docs = await repo.run_aggregate(database, collection, pipeline)
            return json.dumps(docs, default=str, indent=2)
        except Exception as e:
            logger.exception("aggregate() falhou")
            return f"[ERROR] {type(e).__name__}: {e}"

    @mcp.tool()
    async def count_documents(
        database: str,
        collection: str,
        filter: dict[str, Any] | None = None,
    ) -> str:
        """
        Conta documentos que correspondem ao filtro.

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
            filter:     Filtro MongoDB. Padrão: {} (conta todos).

        Returns:
            Número de documentos como string.
        """
        try:
            count = await repo.run_count(database, collection, filter)
            return json.dumps({"count": count})
        except Exception as e:
            logger.exception("count_documents() falhou")
            return f"[ERROR] {type(e).__name__}: {e}"

    @mcp.tool()
    async def insert_documents(
        database: str,
        collection: str,
        documents: list[dict[str, Any]],
    ) -> str:
        """
        Insere um ou mais documentos (requer MONGODB_ALLOW_WRITES=true).

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
            documents:  Lista de documentos a inserir.

        Returns:
            JSON com os IDs inseridos.
        """
        try:
            if len(documents) == 1:
                inserted_id = await repo.run_insert_one(database, collection, documents[0])
                return json.dumps({"inserted_id": inserted_id})
            else:
                inserted_ids = await repo.run_insert_many(database, collection, documents)
                return json.dumps({"inserted_ids": inserted_ids, "count": len(inserted_ids)})
        except PermissionError as e:
            return f"[PERMISSION DENIED] {e}"
        except Exception as e:
            logger.exception("insert_documents() falhou")
            return f"[ERROR] {type(e).__name__}: {e}"

    @mcp.tool()
    async def update_documents(
        database: str,
        collection: str,
        filter: dict[str, Any],
        update: dict[str, Any],
        upsert: bool = False,
    ) -> str:
        """
        Atualiza documentos que correspondem ao filtro (requer MONGODB_ALLOW_WRITES=true).

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
            filter:     Filtro para selecionar documentos (ex: {"status": "pending"}).
            update:     Operação de atualização (ex: {"$set": {"status": "done"}}).
            upsert:     Se True, cria o documento caso não exista. Padrão: False.

        Returns:
            JSON com matched_count, modified_count e upserted_id.
        """
        try:
            result = await repo.run_update_many(database, collection, filter, update, upsert)
            return json.dumps(result)
        except PermissionError as e:
            return f"[PERMISSION DENIED] {e}"
        except Exception as e:
            logger.exception("update_documents() falhou")
            return f"[ERROR] {type(e).__name__}: {e}"

    @mcp.tool()
    async def delete_documents(
        database: str,
        collection: str,
        filter: dict[str, Any],
    ) -> str:
        """
        Remove documentos que correspondem ao filtro (requer MONGODB_ALLOW_WRITES=true).

        Args:
            database:   Nome do database MongoDB.
            collection: Nome da collection.
            filter:     Filtro para selecionar documentos a remover.
                        ATENÇÃO: {} remove TODOS os documentos da collection.

        Returns:
            JSON com deleted_count.
        """
        try:
            deleted = await repo.run_delete_many(database, collection, filter)
            return json.dumps({"deleted_count": deleted})
        except PermissionError as e:
            return f"[PERMISSION DENIED] {e}"
        except Exception as e:
            logger.exception("delete_documents() falhou")
            return f"[ERROR] {type(e).__name__}: {e}"
