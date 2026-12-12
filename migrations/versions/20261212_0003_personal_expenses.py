"""Add personal categories and expenses.

Revision ID: 20261212_0003
Revises: 20261212_0002
"""

from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision = "20261212_0003"
down_revision = "20261212_0002"
branch_labels = None
depends_on = None


DEFAULT_CATEGORIES = (
    ("Food", "#F97316", "utensils"),
    ("Transport", "#3B82F6", "car"),
    ("Housing", "#8B5CF6", "house"),
    ("Shopping", "#EC4899", "shopping-bag"),
    ("Bills", "#14B8A6", "receipt"),
    ("Health", "#22C55E", "heart-pulse"),
    ("Entertainment", "#EAB308", "popcorn"),
    ("Other", "#64748B", "circle"),
)


def upgrade() -> None:
    op.create_table(
        "personal_categories",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("color", sa.String(7), server_default="#64748B", nullable=False),
        sa.Column("icon", sa.String(50), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("user_id", "name", name="uq_personal_category_user_name"),
    )
    op.create_index("ix_personal_categories_user_id", "personal_categories", ["user_id"])

    connection = op.get_bind()
    user_ids = connection.execute(sa.text("SELECT id FROM users")).scalars()
    for user_id in user_ids:
        for name, color, icon in DEFAULT_CATEGORIES:
            connection.execute(
                sa.text(
                    "INSERT INTO personal_categories "
                    "(id, user_id, name, color, icon, is_active) "
                    "VALUES (:id, :user_id, :name, :color, :icon, true)"
                ),
                {
                    "id": uuid4(),
                    "user_id": user_id,
                    "name": name,
                    "color": color,
                    "icon": icon,
                },
            )

    op.create_table(
        "personal_expenses",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "category_id",
            sa.Uuid(),
            sa.ForeignKey("personal_categories.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_personal_expenses_user_id", "personal_expenses", ["user_id"])
    op.create_index("ix_personal_expenses_category_id", "personal_expenses", ["category_id"])
    op.create_index(
        "ix_personal_expenses_user_date",
        "personal_expenses",
        ["user_id", "expense_date"],
    )


def downgrade() -> None:
    op.drop_table("personal_expenses")
    op.drop_table("personal_categories")
