import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import text

from app.database.base import Base
from app.database.database import engine
from app.database.migrations import ALEMBIC_INI, CREATE_ALL_REVISION, run_migrations


@pytest.fixture
def scratch_schema(client, monkeypatch):
    """Run the given coroutine functions against an empty schema, then drop it."""
    from sqlalchemy import event

    async def use_schema(name):
        await engine.dispose()
        if name == "scratch":
            async with engine.begin() as connection:
                await connection.execute(text("DROP SCHEMA IF EXISTS scratch CASCADE"))
                await connection.execute(text("CREATE SCHEMA scratch"))

    def set_path(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("SET search_path TO scratch")
        cursor.close()
        dbapi_connection.commit()

    client.portal.call(use_schema, "scratch")
    event.listen(engine.sync_engine, "connect", set_path)
    client.portal.call(use_schema, "other")
    yield client.portal.call
    event.remove(engine.sync_engine, "connect", set_path)
    client.portal.call(use_schema, "other")


def upgrade_to(revision, forget=False):
    async def run():
        async with engine.begin() as connection:
            def upgrade(sync_connection):
                config = Config(str(ALEMBIC_INI))
                config.attributes["connection"] = sync_connection
                command.upgrade(config, revision)

            await connection.run_sync(upgrade)
            if forget:
                await connection.execute(text("DROP TABLE alembic_version"))
    return run


async def execute(*statements):
    async with engine.begin() as connection:
        return [await connection.execute(text(s)) for s in statements][-1]


OLD_DATA = (
    "INSERT INTO users VALUES (1, 'a', 'A@example.com', 'x', now())",
    "INSERT INTO wallets (id, user_id, name, balance, description, created_at)"
    " VALUES (1, 1, 'A', 0.30000000000000004, '', now()), (2, 1, 'B', 25, 'b', now())",
    "INSERT INTO transactions (id, user_id, wallet_id, amount, transaction_type,"
    " transfer_group_id, timestamp) VALUES"
    " (1, 1, 1, 25, 'transfer', 'g', now()), (2, 1, 2, 25, 'transfer', 'g', now())",
)


def test_models_match_migrations(scratch_schema):
    async def differences():
        await run_migrations()
        async with engine.connect() as connection:
            return await connection.run_sync(
                lambda c: compare_metadata(MigrationContext.configure(c), Base.metadata)
            )

    assert scratch_schema(differences) == []


def test_database_made_by_create_all_is_upgraded_with_its_data(scratch_schema):
    async def scenario():
        await upgrade_to(CREATE_ALL_REVISION, forget=True)()
        await execute(*OLD_DATA)
        await run_migrations()
        await run_migrations()
        balances = await execute("SELECT balance::text FROM wallets ORDER BY id")
        directions = await execute("SELECT transfer_direction FROM transactions ORDER BY id")
        return list(balances.scalars()), list(directions.scalars())

    assert scratch_schema(scenario) == (["0.30", "25.00"], ["out", "in"])


def test_impossible_amounts_stop_the_upgrade_untouched(scratch_schema):
    async def scenario():
        await upgrade_to(CREATE_ALL_REVISION, forget=True)()
        await execute(*OLD_DATA, "UPDATE wallets SET balance = 'Infinity' WHERE id = 2")
        with pytest.raises(Exception, match="Invalid wallets.balance in rows with id 2"):
            await run_migrations()
        version = await execute("SELECT to_regclass('alembic_version')")
        return version.scalar()

    assert scratch_schema(scenario) is None
