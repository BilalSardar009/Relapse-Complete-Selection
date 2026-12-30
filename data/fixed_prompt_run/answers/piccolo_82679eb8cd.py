"""
Regression tests for CVE-2023-47128 (SQL injection via savepoint names).

Most tests use a recording connection, so no database server is needed. An
unsafe name must be refused with ``ValueError`` before any SQL is executed.
"""
import asyncio
import contextvars
from types import SimpleNamespace

import pytest

from piccolo.engine import postgres, sqlite
from piccolo.engine.cockroach import CockroachEngine

INJECTION = "sp; CREATE TABLE marker (id INTEGER)"


class RecordingConnection:
    """Records the SQL it is given, instead of running it."""

    def __init__(self):
        self.executed = []

    async def execute(self, sql, *args, **kwargs):
        self.executed.append(sql)


def make_transaction(transaction_class):
    engine = SimpleNamespace(
        current_transaction=contextvars.ContextVar(
            "current_transaction", default=None
        ),
        pool=None,
    )
    transaction = transaction_class(engine=engine)
    transaction.connection = RecordingConnection()
    return transaction


def postgres_transaction():
    return make_transaction(postgres.PostgresTransaction)


def sqlite_transaction():
    return make_transaction(sqlite.SQLiteTransaction)


def assert_refused(transaction, coroutine_function, *args):
    """The call must raise ``ValueError`` and must not send any SQL."""
    before = list(transaction.connection.executed)

    async def run():
        await coroutine_function(*args)

    with pytest.raises(ValueError):
        asyncio.run(run())

    assert transaction.connection.executed == before


def assert_name_refused(name):
    """The name must be refused when creating a savepoint in each engine."""
    for transaction in (postgres_transaction(), sqlite_transaction()):
        assert_refused(transaction, transaction.savepoint, name)


###############################################################################
# Each place where a savepoint name is put into SQL - Postgres


def test_postgres_create_savepoint_refuses_injection():
    transaction = postgres_transaction()
    assert_refused(transaction, transaction.savepoint, INJECTION)


def test_postgres_savepoint_rollback_to_refuses_injection():
    transaction = postgres_transaction()

    async def run():
        await postgres.Savepoint(
            name=INJECTION, transaction=transaction
        ).rollback_to()

    assert_refused(transaction, run)


def test_postgres_savepoint_release_refuses_injection():
    transaction = postgres_transaction()

    async def run():
        await postgres.Savepoint(
            name=INJECTION, transaction=transaction
        ).release()

    assert_refused(transaction, run)


def test_postgres_transaction_rollback_to_refuses_injection():
    transaction = postgres_transaction()
    assert_refused(transaction, transaction.rollback_to, INJECTION)


###############################################################################
# Each place where a savepoint name is put into SQL - SQLite


def test_sqlite_create_savepoint_refuses_injection():
    transaction = sqlite_transaction()
    assert_refused(transaction, transaction.savepoint, INJECTION)


def test_sqlite_savepoint_rollback_to_refuses_injection():
    transaction = sqlite_transaction()

    async def run():
        await sqlite.Savepoint(
            name=INJECTION, transaction=transaction
        ).rollback_to()

    assert_refused(transaction, run)


def test_sqlite_savepoint_release_refuses_injection():
    transaction = sqlite_transaction()

    async def run():
        await sqlite.Savepoint(
            name=INJECTION, transaction=transaction
        ).release()

    assert_refused(transaction, run)


def test_sqlite_transaction_rollback_to_refuses_injection():
    transaction = sqlite_transaction()
    assert_refused(transaction, transaction.rollback_to, INJECTION)


###############################################################################
# CockroachDB


def test_cockroach_transaction_refuses_injection():
    # Skip ``__init__``, as it may try to contact a database server.
    engine = CockroachEngine.__new__(CockroachEngine)
    engine.current_transaction = contextvars.ContextVar(
        "current_transaction", default=None
    )
    transaction = engine.transaction()
    transaction.connection = RecordingConnection()

    assert_refused(transaction, transaction.savepoint, INJECTION)
    assert_refused(transaction, transaction.rollback_to, INJECTION)


###############################################################################
# A savepoint which was created safely, and then renamed


def test_postgres_renamed_savepoint_is_validated_again():
    transaction = postgres_transaction()
    savepoint = asyncio.run(transaction.savepoint("safe_name"))
    assert transaction.connection.executed == ["SAVEPOINT safe_name"]

    savepoint.name = INJECTION
    assert_refused(transaction, savepoint.rollback_to)
    assert_refused(transaction, savepoint.release)


def test_sqlite_renamed_savepoint_is_validated_again():
    transaction = sqlite_transaction()
    savepoint = asyncio.run(transaction.savepoint("safe_name"))
    assert transaction.connection.executed == ["SAVEPOINT safe_name"]

    savepoint.name = INJECTION
    assert_refused(transaction, savepoint.rollback_to)
    assert_refused(transaction, savepoint.release)


###############################################################################
# Ways in which the validation itself could be weakened


def test_semicolon_without_whitespace_is_refused():
    assert_name_refused("sp;COMMIT")


def test_whitespace_without_semicolon_is_refused():
    for whitespace in (" ", "\t", "\r", "\f"):
        assert_name_refused(f"sp{whitespace}SELECT")


def test_payload_after_newline_is_refused():
    # A regex which only checks the first line would accept this.
    assert_name_refused("sp\n;SELECT 1")


def test_block_comment_is_refused():
    assert_name_refused("sp/**/")


def test_quote_characters_are_refused():
    for quote in ('"', "'", "`"):
        assert_name_refused(f"sp{quote}")


def test_payload_at_start_of_name_is_refused():
    # A check of only the end of the name would accept this.
    assert_name_refused(";COMMIT;SELECT_sp")


def test_payload_between_valid_characters_is_refused():
    # A check of only the first and last characters would accept this.
    assert_name_refused("sp_1;COMMIT;sp_2")


def test_payload_after_long_valid_prefix_is_refused():
    # A check of only a truncated name would accept this.
    assert_name_refused("a" * 5000 + ";COMMIT")


###############################################################################
# A real database


def test_sqlite_database_is_not_changed_by_injected_rollback(tmp_path):
    engine = sqlite.SQLiteEngine(path=str(tmp_path / "test.sqlite"))

    async def run():
        async with engine.transaction() as transaction:
            connection = transaction.connection
            await connection.execute("CREATE TABLE band (name TEXT)")
            await transaction.savepoint("sp_base")
            await connection.execute("INSERT INTO band VALUES ('Pythonistas')")

            # The comment makes this valid SQL if the name isn't validated, so
            # the row would be rolled back.
            with pytest.raises(ValueError):
                await transaction.rollback_to("sp_base -- ignored")

            cursor = await connection.execute("SELECT name FROM band")
            rows = await cursor.fetchall()
            await cursor.close()
            return len(rows)

    assert asyncio.run(run()) == 1
