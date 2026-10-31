"""Tablas iniciales de C-08: dispositivo, lectura, rechazo."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "dispositivo",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("pyme_id", sa.Integer, nullable=False),
        sa.Column("maquina_id", sa.Integer, nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("activo", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "lectura",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("dispositivo_id", sa.String(64), sa.ForeignKey("dispositivo.id"), nullable=False),
        sa.Column("pyme_id", sa.Integer, nullable=False),
        sa.Column("maquina_id", sa.Integer, nullable=False),
        sa.Column("marca_de_tiempo", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("valores", postgresql.JSONB, nullable=False),
        sa.Column("recibido", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("lectura_por_maquina", "lectura", ["pyme_id", "maquina_id", "marca_de_tiempo"])
    op.create_table(
        "rechazo",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("dispositivo_id", sa.String(64), nullable=True),
        sa.Column("motivo", sa.Text, nullable=False),
        sa.Column("creado", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("rechazo")
    op.drop_index("lectura_por_maquina", table_name="lectura")
    op.drop_table("lectura")
    op.drop_table("dispositivo")
