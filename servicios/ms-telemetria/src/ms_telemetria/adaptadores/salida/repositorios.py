"""Adaptadores de salida hacia C-08 (SQLAlchemy). Consultas parametrizadas, sin SQL armado a mano (A05:2025)."""
from datetime import datetime, timezone

from sqlalchemy import insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Engine

from ...dominio.modelos import Dispositivo, Lectura, LecturaEntrante
from .tablas import dispositivo, lectura, rechazo_agregado


class RepositorioDispositivosSQL:
    def __init__(self, motor: Engine):
        self._motor = motor

    def buscar_por_hash_de_token(self, hash_token: str) -> Dispositivo | None:
        with self._motor.connect() as c:
            fila = c.execute(
                select(dispositivo.c.id, dispositivo.c.pyme_id, dispositivo.c.maquina_id)
                .where(dispositivo.c.token_hash == hash_token, dispositivo.c.activo.is_(True))
            ).first()
        return Dispositivo(id=fila.id, pyme_id=fila.pyme_id, maquina_id=fila.maquina_id) if fila else None

    def registrar(self, dispositivo_id: str, pyme_id: int, maquina_id: int, token_hash: str) -> None:
        with self._motor.begin() as c:
            c.execute(insert(dispositivo).values(id=dispositivo_id, pyme_id=pyme_id, maquina_id=maquina_id, token_hash=token_hash))


class RepositorioLecturasSQL:
    def __init__(self, motor: Engine):
        self._motor = motor

    def guardar(self, disp: Dispositivo, entrante: LecturaEntrante) -> Lectura:
        # pyme y máquina salen del dispositivo registrado, nunca del cuerpo de la petición.
        valores = dict(dispositivo_id=disp.id, uuid_cliente=str(entrante.uuid_cliente), pyme_id=disp.pyme_id,
                       maquina_id=disp.maquina_id, marca_de_tiempo=entrante.marca_de_tiempo, valores=entrante.valores)
        with self._motor.begin() as c:
            id_ = c.execute(
                pg_insert(lectura).values(**valores)
                .on_conflict_do_nothing(index_elements=["uuid_cliente"])
                .returning(lectura.c.id)
            ).scalar()
            if id_ is None:                                # ya existía: devolver su id (DT-68)
                id_ = c.execute(select(lectura.c.id).where(lectura.c.uuid_cliente == valores["uuid_cliente"])).scalar_one()
        return Lectura(id=id_, uuid_cliente=valores["uuid_cliente"], dispositivo_id=disp.id, pyme_id=disp.pyme_id,
                       maquina_id=disp.maquina_id, marca_de_tiempo=entrante.marca_de_tiempo, valores=entrante.valores)

    def listar(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int) -> list[Lectura]:
        consulta = (
            select(lectura).where(
                lectura.c.pyme_id == pyme_id, lectura.c.maquina_id == maquina_id,
                lectura.c.marca_de_tiempo >= desde, lectura.c.marca_de_tiempo < hasta,
            ).order_by(lectura.c.marca_de_tiempo.desc()).limit(limite)
        )
        with self._motor.connect() as c:
            return [Lectura(id=f.id, uuid_cliente=f.uuid_cliente or "", dispositivo_id=f.dispositivo_id,
                            pyme_id=f.pyme_id, maquina_id=f.maquina_id,
                            marca_de_tiempo=f.marca_de_tiempo, valores=f.valores) for f in c.execute(consulta)]


class RegistroDeRechazosSQL:
    def __init__(self, motor: Engine):
        self._motor = motor

    def registrar(self, dispositivo_id: str | None, motivo: str) -> None:
        # DT-58: una sola fila por (clave, motivo, minuto); el conteo crece en vez de insertar una fila por ataque.
        clave = dispositivo_id or "desconocido"
        minuto = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        with self._motor.begin() as c:
            fila = c.execute(
                select(rechazo_agregado.c.id, rechazo_agregado.c.conteo).where(
                    rechazo_agregado.c.clave == clave,
                    rechazo_agregado.c.motivo == motivo,
                    rechazo_agregado.c.minuto == minuto,
                )
            ).first()
            if fila:
                c.execute(rechazo_agregado.update().where(rechazo_agregado.c.id == fila.id).values(conteo=fila.conteo + 1))
            else:
                c.execute(insert(rechazo_agregado).values(clave=clave, motivo=motivo, minuto=minuto, conteo=1))
