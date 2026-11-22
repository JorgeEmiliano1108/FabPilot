"""DT-58: agregación de rechazos por clave/motivo/ventana para que un atacante no llene la tabla."""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.create_table(
        "rechazo_agregado",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("clave", sa.String(64), nullable=False),
        sa.Column("motivo", sa.Text, nullable=False),
        sa.Column("minuto", sa.DateTime(timezone=True), nullable=False),
        sa.Column("conteo", sa.Integer, nullable=False, server_default="1"),
        sa.UniqueConstraint("clave", "motivo", "minuto", name="uq_rechazo_agregado"),
    )


def downgrade() -> None:
    op.drop_table("rechazo_agregado")
