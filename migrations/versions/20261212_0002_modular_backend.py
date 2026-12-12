"""Add email verification and categories.

Revision ID: 20261212_0002
Revises: 20261212_0001
"""

from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision = "20261212_0002"
down_revision = "20261212_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_email_verified", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.rename_table("refresh_tokens", "refresh_sessions")
    op.execute("ALTER INDEX ix_refresh_tokens_jti RENAME TO ix_refresh_sessions_jti")
    op.execute("ALTER INDEX ix_refresh_tokens_user_id RENAME TO ix_refresh_sessions_user_id")
    op.drop_column("refresh_sessions", "updated_at")

    op.create_table(
        "email_otps",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_email_otps_user_id", "email_otps", ["user_id"])
    op.create_table(
        "categories",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "group_id", sa.Uuid(), sa.ForeignKey("groups.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("color", sa.String(7), server_default="#64748B", nullable=False),
        sa.Column("icon", sa.String(50), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("group_id", "name", name="uq_category_group_name"),
    )
    op.create_index("ix_categories_group_id", "categories", ["group_id"])

    connection = op.get_bind()
    groups = connection.execute(sa.text("SELECT id, created_by FROM groups")).all()
    other_categories: dict[object, object] = {}
    for group_id, created_by in groups:
        category_id = uuid4()
        other_categories[group_id] = category_id
        connection.execute(
            sa.text(
                "INSERT INTO categories "
                "(id, group_id, name, color, icon, is_active, created_by) "
                "VALUES (:id, :group_id, 'Other', '#64748B', 'circle', true, :created_by)"
            ),
            {"id": category_id, "group_id": group_id, "created_by": created_by},
        )

    op.add_column("expenses", sa.Column("category_id", sa.Uuid(), nullable=True))
    for group_id, category_id in other_categories.items():
        connection.execute(
            sa.text("UPDATE expenses SET category_id=:category_id WHERE group_id=:group_id"),
            {"category_id": category_id, "group_id": group_id},
        )
    op.alter_column("expenses", "category_id", nullable=False)
    op.create_foreign_key(
        "fk_expenses_category_id",
        "expenses",
        "categories",
        ["category_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_expenses_category_id", "expenses", ["category_id"])
    op.drop_column("expenses", "category")
    op.drop_column("settlements", "updated_at")


def downgrade() -> None:
    op.add_column(
        "settlements",
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.add_column(
        "expenses", sa.Column("category", sa.String(50), server_default="other", nullable=False)
    )
    op.drop_index("ix_expenses_category_id", table_name="expenses")
    op.drop_constraint("fk_expenses_category_id", "expenses", type_="foreignkey")
    op.drop_column("expenses", "category_id")
    op.drop_table("categories")
    op.drop_table("email_otps")
    op.add_column(
        "refresh_sessions",
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.execute("ALTER INDEX ix_refresh_sessions_jti RENAME TO ix_refresh_tokens_jti")
    op.execute("ALTER INDEX ix_refresh_sessions_user_id RENAME TO ix_refresh_tokens_user_id")
    op.rename_table("refresh_sessions", "refresh_tokens")
    op.drop_column("users", "is_email_verified")
