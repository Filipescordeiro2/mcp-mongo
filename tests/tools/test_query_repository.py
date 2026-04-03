"""
Testes de integração — QueryRepository.
Requer MongoDB rodando. Usa database 'test_mcp_tmp' que é criado e destruído.
"""

from __future__ import annotations

import pytest

from mcp_mongo.config import get_settings
from mcp_mongo.repositories import QueryRepository

DB = "test_mcp_tmp"
COLL = "query_test"


@pytest.fixture(autouse=True)
async def clean_collection(db_client):
    """Garante collection limpa antes e depois de cada teste."""
    db_client.get_collection(DB, COLL)
    yield
    await db_client.get_collection(DB, COLL).drop()


@pytest.fixture()
def repo():
    return QueryRepository()


@pytest.fixture()
async def sample_docs(db_client):
    """Insere documentos de exemplo diretamente via Motor."""
    coll = db_client.get_collection(DB, COLL)
    await coll.insert_many([
        {"name": "Alice", "age": 30, "status": "active"},
        {"name": "Bob",   "age": 25, "status": "inactive"},
        {"name": "Carol", "age": 35, "status": "active"},
    ])


# ── Leitura ────────────────────────────────────────────────────────────────


async def test_find_all(repo, sample_docs):
    docs = await repo.run_find(DB, COLL)
    assert len(docs) == 3


async def test_find_with_filter(repo, sample_docs):
    docs = await repo.run_find(DB, COLL, filter={"status": "active"})
    assert len(docs) == 2
    assert all(d["status"] == "active" for d in docs)


async def test_find_one(repo, sample_docs):
    doc = await repo.run_find_one(DB, COLL, filter={"name": "Bob"})
    assert doc is not None
    assert doc["age"] == 25


async def test_find_one_missing(repo, sample_docs):
    doc = await repo.run_find_one(DB, COLL, filter={"name": "Zzz"})
    assert doc is None


async def test_find_with_projection(repo, sample_docs):
    docs = await repo.run_find(DB, COLL, projection={"name": 1, "_id": 0})
    assert all("age" not in d for d in docs)
    assert all("name" in d for d in docs)


async def test_find_limit(repo, sample_docs):
    docs = await repo.run_find(DB, COLL, limit=2)
    assert len(docs) == 2


async def test_aggregate(repo, sample_docs):
    pipeline = [
        {"$match": {"status": "active"}},
        {"$group": {"_id": "$status", "total": {"$sum": 1}}},
    ]
    results = await repo.run_aggregate(DB, COLL, pipeline)
    assert len(results) == 1
    assert results[0]["total"] == 2


async def test_count(repo, sample_docs):
    count = await repo.run_count(DB, COLL)
    assert count == 3

    active_count = await repo.run_count(DB, COLL, filter={"status": "active"})
    assert active_count == 2


# ── Escrita (desabilitada por padrão) ─────────────────────────────────────


async def test_insert_blocked_without_allow_writes(repo):
    assert get_settings().database.allow_writes is False
    with pytest.raises(PermissionError, match="MONGODB_ALLOW_WRITES"):
        await repo.run_insert_one(DB, COLL, {"name": "Test"})


async def test_update_blocked_without_allow_writes(repo, sample_docs):
    with pytest.raises(PermissionError):
        await repo.run_update_many(DB, COLL, {"name": "Alice"}, {"$set": {"age": 99}})


async def test_delete_blocked_without_allow_writes(repo, sample_docs):
    with pytest.raises(PermissionError):
        await repo.run_delete_many(DB, COLL, {"name": "Alice"})
