from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, Index, Integer, MetaData, String, Table, Text, true
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP
from sqlalchemy.sql import func

metadata = MetaData()

dispositivo = Table(
    "dispositivo", metadata,
    Column("id", String(64), primary_key=True),
    Column("pyme_id", Integer, nullable=False),
    Column("maquina_id", Integer, nullable=False),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("activo", Boolean, nullable=False, server_default=true()),
)
lectura = Table(
    "lectura", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("dispositivo_id", String(64), ForeignKey("dispositivo.id"), nullable=False),
    Column("pyme_id", Integer, nullable=False),
    Column("maquina_id", Integer, nullable=False),
    Column("marca_de_tiempo", TIMESTAMP(timezone=True), nullable=False),
    Column("valores", JSONB, nullable=False),
    Column("recibido", TIMESTAMP(timezone=True), nullable=False, server_default=func.now()),
    Index("lectura_por_maquina", "pyme_id", "maquina_id", "marca_de_tiempo"),
)
rechazo = Table(
    "rechazo", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("dispositivo_id", String(64), nullable=True),
    Column("motivo", Text, nullable=False),
    Column("creado", TIMESTAMP(timezone=True), nullable=False, server_default=func.now()),
)
