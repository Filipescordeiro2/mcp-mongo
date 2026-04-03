"""
Testes de integração — SchemaRepository.
Requer MongoDB rodando. Usa database 'test_mcp_tmp'.
"""

from __future__ import annotations

import pytest

from mcp_mongo.repositories import SchemaRepository

DB = "test_mcp_tmp"
COLL = "schema_test"


@pytest.fixture(autouse=True)
async def seed_collection(db_client):
    """Popula e depois destrói a collection de teste."""
    coll = db_client.get_collection(DB, COLL)
    await coll.insert_many([
        {"name": "Alice", "age": 30, "address": {"city": "SP", "zip": "01000-000"}},
        {"name": "Bob",   "age": 25, "tags": ["python", "mongodb"]},
        {"name": "Carol", "age": 35, "address": {"city": "RJ"}},
    ])
    yield
    await coll.drop()


@pytest.fixture()
def repo():
    return SchemaRepository()


# ── list_databases ─────────────────────────────────────────────────────────


async def test_list_databases_excludes_system(repo):
    dbs = await repo.list_databases()
    names = [d["database"] for d in dbs]
    assert "admin" not in names
    assert "local" not in names
    assert "config" not in names


async def test_list_databases_includes_test_db(repo):
    dbs = await repo.list_databases()
    names = [d["database"] for d in dbs]
    assert DB in names


# ── list_collections ───────────────────────────────────────────────────────


async def test_list_collections(repo):
    colls = await repo.list_collections(DB)
    names = [c["collection"] for c in colls]
    assert COLL in names


# ── describe_collection ────────────────────────────────────────────────────


async def test_describe_collection_fields(repo):
    fields = await repo.describe_collection(DB, COLL)
    field_names = [f["field"] for f in fields]
    assert "name" in field_names
    assert "age" in field_names


async def test_describe_collection_nested_fields(repo):
    fields = await repo.describe_collection(DB, COLL)
    field_names = [f["field"] for f in fields]
    # Documentos com address devem gerar campos nested
    assert "address.city" in field_names


async def test_describe_collection_types(repo):
    fields = await repo.describe_collection(DB, COLL)
    field_map = {f["field"]: f for f in fields}
    assert field_map["name"]["dominant_type"] == "string"
    assert field_map["age"]["dominant_type"] in ("int", "float")


async def test_describe_empty_collection(repo, db_client):
    empty_coll = "empty_schema_test"
    # Cria collection vazia
    await db_client.get_database(DB).create_collection(empty_coll)
    try:
        fields = await repo.describe_collection(DB, empty_coll)
        assert fields == []
    finally:
        await db_client.get_collection(DB, empty_coll).drop()


# ── list_indexes ───────────────────────────────────────────────────────────


async def test_list_indexes_has_id(repo):
    indexes = await repo.list_indexes(DB, COLL)
    names = [i["name"] for i in indexes]
    assert "_id_" in names


async def test_list_indexes_after_create(repo, db_client):
    coll = db_client.get_collection(DB, COLL)
    await coll.create_index([("name", 1)], unique=True, name="name_unique")
    try:
        indexes = await repo.list_indexes(DB, COLL)
        index_map = {i["name"]: i for i in indexes}
        assert "name_unique" in index_map
        assert index_map["name_unique"]["unique"] is True
    finally:
        await coll.drop_index("name_unique")


# ── get_collection_stats ───────────────────────────────────────────────────


async def test_get_collection_stats(repo):
    stats = await repo.get_collection_stats(DB, COLL)
    assert stats["collection"] == COLL
    assert stats["database"] == DB
    assert stats["document_count"] == 3
    assert stats["index_count"] is not None
