"""store money exactly and record transfer direction

Revision ID: a84d6c0b71f2
Revises: bda98801afc2
Create Date: 2027-01-01 21:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a84d6c0b71f2'
down_revision: Union[str, Sequence[str], None] = 'bda98801afc2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

MONEY_COLUMNS = (
    ("transactions", "amount", 12),
    ("wallets", "balance", 18),
)


def upgrade() -> None:
    for table, column, precision in MONEY_COLUMNS:
        # Infinity, NaN and oversized values used to be accepted but have no
        # exact equivalent. Stop with a clear message rather than guess.
        op.execute(f"""
            DO $$
            DECLARE bad_ids text;
            BEGIN
                SELECT string_agg(id::text, ', ') INTO bad_ids
                FROM {table}
                WHERE {column} = 'NaN' OR abs({column}) >= 1e{precision - 2};
                IF bad_ids IS NOT NULL THEN
                    RAISE EXCEPTION
                        'Invalid {table}.{column} in rows with id %. Correct them and retry.',
                        bad_ids;
                END IF;
            END $$
        """)
        op.alter_column(
            table,
            column,
            existing_type=sa.Float(),
            type_=sa.Numeric(precision, 2),
            existing_nullable=False,
            postgresql_using=f"round({column}::numeric, 2)",
        )

    op.add_column(
        "transactions",
        sa.Column("transfer_direction", sa.String(length=3), nullable=True),
    )
    # The source row of a transfer has always been inserted first.
    op.execute("""
        UPDATE transactions AS t
        SET transfer_direction = CASE WHEN t.id = pair.first_id THEN 'out' ELSE 'in' END
        FROM (
            SELECT transfer_group_id, min(id) AS first_id
            FROM transactions
            WHERE transfer_group_id IS NOT NULL
            GROUP BY transfer_group_id
        ) AS pair
        WHERE t.transfer_group_id = pair.transfer_group_id
    """)
    op.create_index(
        "ix_transactions_transfer_group_id", "transactions", ["transfer_group_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_transactions_transfer_group_id", table_name="transactions")
    op.drop_column("transactions", "transfer_direction")

    for table, column, precision in MONEY_COLUMNS:
        op.alter_column(
            table,
            column,
            existing_type=sa.Numeric(precision, 2),
            type_=sa.Float(),
            existing_nullable=False,
        )
