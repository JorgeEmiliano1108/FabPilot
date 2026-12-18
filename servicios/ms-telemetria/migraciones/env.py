"""Migraciones de C-08. Se ejecutan con el usuario migraciones_telemetria (no corre en producción)."""
from alembic import context
from sqlalchemy import create_engine

from ms_telemetria.arranque.config import leer

url = (f"postgresql+psycopg://{leer('DB_USER', 'migraciones_telemetria')}:{leer('DB_PASSWORD', obligatorio=True)}"
       f"@{leer('DB_HOST', 'postgres-telemetria')}:{leer('DB_PORT', '5432')}/{leer('DB_NAME', 'telemetria')}")

motor = create_engine(url)
try:
    with motor.connect() as conexion:
        context.configure(connection=conexion)
        with context.begin_transaction():
            context.run_migrations()
finally:
    motor.dispose()  # DT-32: el pool se cierra aquí; antes quedaba abierto hasta la recolección de basura
