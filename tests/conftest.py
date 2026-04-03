"""
Configuração de testes — integração real com MongoDB.
Defina TEST_MONGODB_URI ou as vars MONGODB_* antes de executar.

Exemplo:
  TEST_MONGODB_URI=mongodb://localhost:27017/test_mcp pytest
"""

from __future__ import annotations

import os

import pytest_asyncio

from mcp_mongo.config import reset_settings
from mcp_mongo.database import get_db


@pytest_asyncio.fixture(scope="session", autouse=True)
async def db_client():
    """Abre/fecha o client Motor uma vez por sessão de testes."""
    # Permite sobrescrever a URI via variável de ambiente de teste
    test_uri = os.getenv("TEST_MONGODB_URI")
    if test_uri:
        os.environ["MONGODB_URI"] = test_uri
        reset_settings()

    db = get_db()
    await db.connect()
    yield db
    await db.disconnect()
