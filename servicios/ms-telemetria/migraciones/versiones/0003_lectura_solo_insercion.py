"""DT-68: las lecturas son de solo inserción para el rol de la aplicación.

`init-servicio.sh` da SELECT, INSERT y UPDATE por defecto sobre las tablas nuevas; una Lectura nunca se modifica, así que el
UPDATE se revoca de forma explícita sobre `lectura`. `rechazo_agregado` lo conserva (su contador `ON CONFLICT` lo necesita, DT-58).
El rol se lee de SVC_ROLE (por defecto `svc_telemetria`); si no existe (bases de prueba sin roles), no hay nada que revocar.
"""
import os
import re

from alembic import op

revision = "0003"
down_revision = "0002"


def _rol() -> str:
    rol = os.environ.get("SVC_ROLE", "svc_telemetria")
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", rol):
        raise ValueError("SVC_ROLE no es un identificador válido")
    return rol


def upgrade() -> None:
    rol = _rol()
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}') THEN "
               f"REVOKE UPDATE, DELETE, TRUNCATE ON lectura FROM {rol}; END IF; END $$")


def downgrade() -> None:
    rol = _rol()
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}') THEN "
               f"GRANT UPDATE ON lectura TO {rol}; END IF; END $$")
