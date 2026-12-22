"""DT-68: una máquina tiene una sola lectura por instante.

El índice de consulta pasa a ser único. Si la base ya tuviera repetidas, la migración falla y no borra nada: hay que decidir
cuál se conserva.
"""
from alembic import op

revision = "0004"
down_revision = "0003"

COLUMNAS = ["pyme_id", "maquina_id", "marca_de_tiempo"]


def upgrade() -> None:
    op.drop_index("lectura_por_maquina", table_name="lectura")
    op.create_index("lectura_por_maquina", "lectura", COLUMNAS, unique=True)


def downgrade() -> None:
    op.drop_index("lectura_por_maquina", table_name="lectura")
    op.create_index("lectura_por_maquina", "lectura", COLUMNAS)
