from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

from app.database.database import engine

ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"

# Databases set up by create_all() before migrations ran at startup have this
# schema but no recorded version.
CREATE_ALL_REVISION = "bda98801afc2"

# Arbitrary id for the lock that stops two instances migrating at once.
MIGRATION_LOCK_ID = 7_301_946


def _upgrade(connection: Connection) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["connection"] = connection

    inspector = inspect(connection)

    if inspector.has_table("users") and not inspector.has_table("alembic_version"):
        columns = {column["name"] for column in inspector.get_columns("categories")}
        if "icon" not in columns:
            raise RuntimeError(
                "The database has no migration history and an unknown schema. "
                "Run 'alembic stamp <revision>' with the matching revision first."
            )
        command.stamp(config, CREATE_ALL_REVISION)

    command.upgrade(config, "head")


async def run_migrations() -> None:
    """Bring the database up to the latest schema, all or nothing."""
    async with engine.begin() as connection:
        await connection.execute(
            text("SELECT pg_advisory_xact_lock(:id)"), {"id": MIGRATION_LOCK_ID}
        )
        await connection.run_sync(_upgrade)
