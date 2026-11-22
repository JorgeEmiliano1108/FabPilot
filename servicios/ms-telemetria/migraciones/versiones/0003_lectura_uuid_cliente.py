"""DT-68: id de idempotencia generado en el dispositivo (RF-13 aplicado a lecturas)."""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.add_column("lectura", sa.Column("uuid_cliente", sa.String(36), nullable=True))
    op.execute("UPDATE lectura SET uuid_cliente = gen_random_uuid()::text WHERE uuid_cliente IS NULL")
    op.alter_column("lectura", "uuid_cliente", nullable=False)
    op.create_unique_constraint("uq_lectura_uuid_cliente", "lectura", ["uuid_cliente"])


def downgrade() -> None:
    op.drop_constraint("uq_lectura_uuid_cliente", "lectura", type_="unique")
    op.drop_column("lectura", "uuid_cliente")
