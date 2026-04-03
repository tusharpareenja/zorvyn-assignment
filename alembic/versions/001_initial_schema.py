"""Initial schema: users and financial_records.

Revision ID: 001
Revises:
Create Date: 2026-04-01

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("viewer", "analyst", "admin", name="user_role", native_enum=False),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum("active", "inactive", name="user_status", native_enum=False),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=False)

    op.create_table(
        "financial_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column(
            "type",
            sa.Enum("income", "expense", name="transaction_type", native_enum=False),
            nullable=False,
        ),
        sa.Column("category", sa.String(length=128), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_financial_records_category"), "financial_records", ["category"], unique=False
    )
    op.create_index(
        op.f("ix_financial_records_transaction_date"),
        "financial_records",
        ["transaction_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_financial_records_created_by_id"),
        "financial_records",
        ["created_by_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_financial_records_deleted_at"),
        "financial_records",
        ["deleted_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_financial_records_deleted_at"), table_name="financial_records")
    op.drop_index(op.f("ix_financial_records_created_by_id"), table_name="financial_records")
    op.drop_index(op.f("ix_financial_records_transaction_date"), table_name="financial_records")
    op.drop_index(op.f("ix_financial_records_category"), table_name="financial_records")
    op.drop_table("financial_records")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
