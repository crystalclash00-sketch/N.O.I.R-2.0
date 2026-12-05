"""Add private user memory items."""
from alembic import op
import sqlalchemy as sa

revision = "0003_memory"
down_revision = "0002_conversations"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "memory_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="note"),
        sa.Column("content", sa.String(length=2000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_memory_items_id", "memory_items", ["id"])
    op.create_index("ix_memory_items_user_id", "memory_items", ["user_id"])


def downgrade():
    op.drop_index("ix_memory_items_user_id", table_name="memory_items")
    op.drop_index("ix_memory_items_id", table_name="memory_items")
    op.drop_table("memory_items")
