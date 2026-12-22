"""Adaptadores de salida hacia C-08 (SQLAlchemy). Consultas parametrizadas, sin SQL armado a mano (A05:2025)."""
from datetime import datetime, timezone

from sqlalchemy import func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as insert_pg
from sqlalchemy.engine import Engine

from ...dominio.modelos import CalidadDeMaquina, Dispositivo, Lectura, LecturaEntrante, MotivoDeRechazo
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

    def registrar(self, id: str, pyme_id: int, maquina_id: int, token_hash: str) -> None:
        with self._motor.begin() as c:
            c.execute(insert(dispositivo).values(id=id, pyme_id=pyme_id, maquina_id=maquina_id, token_hash=token_hash))

    def retirar_de_pyme(self, pyme_id: int) -> list[str]:
        return self._marcar(False, dispositivo.c.pyme_id == pyme_id)

    def reactivar(self, pyme_id: int, ids: list[str]) -> list[str]:
        return self._marcar(True, dispositivo.c.pyme_id == pyme_id, dispositivo.c.id.in_(ids))

    def _marcar(self, activo: bool, *filtros) -> list[str]:
        with self._motor.begin() as c:
            filas = c.execute(update(dispositivo).where(*filtros, dispositivo.c.activo.is_(not activo))
                              .values(activo=activo).returning(dispositivo.c.id))
            return sorted(f.id for f in filas)


class RepositorioLecturasSQL:
    def __init__(self, motor: Engine):
        self._motor = motor

    def guardar(self, disp: Dispositivo, entrante: LecturaEntrante) -> Lectura:
        # pyme y máquina salen del dispositivo registrado, nunca del cuerpo de la petición.
        instante = (lectura.c.pyme_id == disp.pyme_id, lectura.c.maquina_id == disp.maquina_id,
                    lectura.c.marca_de_tiempo == entrante.marca_de_tiempo)
        with self._motor.begin() as c:
            id_ = c.execute(
                insert_pg(lectura).values(
                    dispositivo_id=disp.id, pyme_id=disp.pyme_id, maquina_id=disp.maquina_id,
                    marca_de_tiempo=entrante.marca_de_tiempo, valores=entrante.valores,
                ).on_conflict_do_nothing(index_elements=["pyme_id", "maquina_id", "marca_de_tiempo"])
                .returning(lectura.c.id)
            ).scalar_one_or_none()
            if id_ is None:  # DT-68: ya existía; `lectura` es de solo inserción, así que se devuelve tal cual.
                f = c.execute(select(lectura).where(*instante)).one()
                return Lectura(id=f.id, dispositivo_id=f.dispositivo_id, pyme_id=f.pyme_id, maquina_id=f.maquina_id,
                               marca_de_tiempo=f.marca_de_tiempo, valores=f.valores)
        return Lectura(id=id_, dispositivo_id=disp.id, pyme_id=disp.pyme_id, maquina_id=disp.maquina_id,
                       marca_de_tiempo=entrante.marca_de_tiempo, valores=entrante.valores)

    def listar(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int) -> list[Lectura]:
        consulta = (
            select(lectura).where(
                lectura.c.pyme_id == pyme_id, lectura.c.maquina_id == maquina_id,
                lectura.c.marca_de_tiempo >= desde, lectura.c.marca_de_tiempo < hasta,
            ).order_by(lectura.c.marca_de_tiempo.desc()).limit(limite)
        )
        with self._motor.connect() as c:
            return [Lectura(id=f.id, dispositivo_id=f.dispositivo_id, pyme_id=f.pyme_id, maquina_id=f.maquina_id,
                            marca_de_tiempo=f.marca_de_tiempo, valores=f.valores) for f in c.execute(consulta)]

    def ultimas(self, pyme_id: int) -> list[tuple[int, datetime]]:
        # DISTINCT ON es de PostgreSQL y ya se ordenó por (máquina, marca descendente): una fila por Máquina.
        consulta = (
            select(lectura.c.maquina_id, lectura.c.marca_de_tiempo)
            .where(lectura.c.pyme_id == pyme_id)
            .distinct(lectura.c.maquina_id)
            .order_by(lectura.c.maquina_id, lectura.c.marca_de_tiempo.desc())
        )
        with self._motor.connect() as c:
            return [(f.maquina_id, f.marca_de_tiempo) for f in c.execute(consulta)]


class RegistroDeRechazosSQL:
    def __init__(self, motor: Engine):
        self._motor = motor

    def registrar(self, dispositivo_id: str | None, motivo: str) -> None:
        """DT-58: UNA fila por (clave, motivo, minuto) con contador; `ON CONFLICT` evita la carrera
        entre dos peticiones concurrentes que llegan en el mismo minuto."""
        clave = dispositivo_id or "desconocido"
        minuto = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        with self._motor.begin() as c:
            c.execute(
                insert_pg(rechazo_agregado).values(clave=clave, motivo=motivo, minuto=minuto, conteo=1)
                .on_conflict_do_update(
                    constraint="uq_rechazo_agregado",
                    set_={"conteo": rechazo_agregado.c.conteo + 1},
                )
            )

    def calidad(self, pyme_id: int, desde: datetime, hasta: datetime) -> list[CalidadDeMaquina]:
        """ND-03: aceptadas de `lectura` y rechazadas del agregado, por Máquina.

        El agregado guarda el id del dispositivo, no la Máquina: se une con `dispositivo` y solo
        cuenta lo que se puede atribuir a la PYME. Un rechazo sin dispositivo conocido no es de nadie.
        """
        rechazos = (
            select(dispositivo.c.maquina_id, rechazo_agregado.c.motivo, func.sum(rechazo_agregado.c.conteo))
            .select_from(rechazo_agregado.join(dispositivo, dispositivo.c.id == rechazo_agregado.c.clave))
            .where(dispositivo.c.pyme_id == pyme_id,
                   rechazo_agregado.c.minuto >= desde, rechazo_agregado.c.minuto < hasta)
            .group_by(dispositivo.c.maquina_id, rechazo_agregado.c.motivo)
            .order_by(dispositivo.c.maquina_id, func.sum(rechazo_agregado.c.conteo).desc())
        )
        aceptadas = (
            select(lectura.c.maquina_id, func.count())
            .where(lectura.c.pyme_id == pyme_id,
                   lectura.c.marca_de_tiempo >= desde, lectura.c.marca_de_tiempo < hasta)
            .group_by(lectura.c.maquina_id)
        )
        with self._motor.connect() as c:
            por_maquina: dict[int, dict] = {}
            for maquina_id, aceptadas_n in c.execute(aceptadas):
                por_maquina.setdefault(maquina_id, {"aceptadas": aceptadas_n, "motivos": []})
            for maquina_id, motivo, conteo in c.execute(rechazos):
                fila = por_maquina.setdefault(maquina_id, {"aceptadas": 0, "motivos": []})
                fila["motivos"].append(MotivoDeRechazo(motivo=motivo, conteo=int(conteo)))
        return [CalidadDeMaquina(maquina_id=m, aceptadas=f["aceptadas"],
                                 rechazadas=sum(x.conteo for x in f["motivos"]), motivos=f["motivos"])
                for m, f in sorted(por_maquina.items())]
