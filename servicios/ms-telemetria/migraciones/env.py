"""Migraciones de C-08. Se ejecutan con el usuario migraciones_telemetria (no corre en producción)."""
from alembic import context
from sqlalchemy import create_engine

from ms_telemetria.arranque.base_de_datos import url_base_de_datos

# DT-80: la misma URL que la app, con el rol de migraciones como usuario por defecto (DB_USER manda si está).
url = url_base_de_datos(usuario_por_defecto="migraciones_telemetria")

motor = create_engine(url)
try:
    with motor.connect() as conexion:
        context.configure(connection=conexion)
        with context.begin_transaction():
            context.run_migrations()
finally:
    motor.dispose()  # DT-32: el pool se cierra aquí; antes quedaba abierto hasta la recolección de basura
