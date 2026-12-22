"""Casos de uso de C-06. Dependen de puertos (Protocol), nunca de adaptadores."""
import hashlib
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from .errores import (
    ConsultaNoPermitida,
    DispositivoDesconocido,
    LecturaDemasiadoAntigua,
    LecturaEnConflicto,
    TokenDeOtroDispositivo,
)
from .modelos import CalidadDeMaquina, Lectura, LecturaEntrante

if TYPE_CHECKING:  # Solo para anotar tipos: en ejecución el dominio no importa `puertos` (ADR 0012).
    from ..puertos.salida import RegistroDeRechazos, RepositorioDispositivos, RepositorioLecturas

VENTANA_MAXIMA = timedelta(days=30)  # [meta propuesta] misma ventana que T-01 (Matriz §6.3)
LIMITE_MAXIMO_FILAS = 5000  # [Supuesto]
EDAD_MAXIMA_DE_LECTURA = timedelta(days=30)  # [Supuesto] ADR 0063: cubre cortes de red y no deja rellenar historial antiguo


def hash_de_token(token: str) -> str:
    """Los tokens de dispositivo (SA-05) solo se guardan como hash."""
    return hashlib.sha256(token.encode()).hexdigest()


class RegistrarDispositivo:
    """Alta de un dispositivo (SA-05) por el mismo puerto que usa la ingesta.

    DT-80: antes la CLI insertaba directo en la tabla y el adaptador SQL no tenía
    `registrar`; ahora el camino es único y el token se muestra una sola vez.
    """

    def __init__(self, dispositivos: RepositorioDispositivos):
        self._dispositivos = dispositivos

    def __call__(self, id: str, pyme_id: int, maquina_id: int) -> str:
        import secrets

        token = secrets.token_urlsafe(32)
        self._dispositivos.registrar(id, pyme_id, maquina_id, hash_de_token(token))
        return token


class RecibirLectura:
    def __init__(self, dispositivos: RepositorioDispositivos, lecturas: RepositorioLecturas, rechazos: RegistroDeRechazos,
                 edad_maxima: timedelta = EDAD_MAXIMA_DE_LECTURA):
        self._dispositivos, self._lecturas, self._rechazos = dispositivos, lecturas, rechazos
        self._edad_maxima = edad_maxima

    def __call__(self, token: str, lectura: LecturaEntrante) -> Lectura:
        dispositivo = self._dispositivos.buscar_por_hash_de_token(hash_de_token(token))
        if dispositivo is None:
            self._rechazos.registrar(None, "token de dispositivo desconocido")
            raise DispositivoDesconocido()
        if dispositivo.id != lectura.dispositivo_id:
            self._rechazos.registrar(dispositivo.id, "token de otro dispositivo")
            raise TokenDeOtroDispositivo()
        if lectura.marca_de_tiempo < datetime.now(timezone.utc) - self._edad_maxima:
            self._rechazos.registrar(dispositivo.id, "lectura demasiado antigua")
            raise LecturaDemasiadoAntigua()
        guardada = self._lecturas.guardar(dispositivo, lectura)
        # Un reenvío idéntico es inocuo; el mismo instante con otros valores sería reescribir el historial.
        if guardada.valores != lectura.valores:
            self._rechazos.registrar(dispositivo.id, "lectura duplicada con otros valores")
            raise LecturaEnConflicto()
        return guardada


class ConsultarLecturas:
    def __init__(self, lecturas: RepositorioLecturas):
        self._lecturas = lecturas

    def __call__(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int) -> list[Lectura]:
        if hasta <= desde or hasta - desde > VENTANA_MAXIMA:
            raise ConsultaNoPermitida("La ventana debe ser positiva y de 30 días como máximo.")
        if not 1 <= limite <= LIMITE_MAXIMO_FILAS:
            raise ConsultaNoPermitida(f"El límite debe estar entre 1 y {LIMITE_MAXIMO_FILAS}.")
        return self._lecturas.listar(pyme_id, maquina_id, desde, hasta, limite)

    def ultimas(self, pyme_id: int) -> list[tuple[int, datetime]]:
        """Última Lectura por Máquina de la PYME (ADR 0062, DT-86): C-03 decide el Modo con ella.

        Una sola llamada por panel en vez de una por Máquina. Sin ventana: una Máquina puede
        llevar semanas muda y aun así saberse Predictiva.
        """
        return self._lecturas.ultimas(pyme_id)


class RegistrarRechazoDeEsquema:
    """RF-04: una lectura fuera de esquema (422) deja registro. No se guarda el contenido recibido, solo qué campos fallaron."""

    def __init__(self, dispositivos: RepositorioDispositivos, rechazos: RegistroDeRechazos):
        self._dispositivos, self._rechazos = dispositivos, rechazos

    def __call__(self, token: str | None, campos: list[str]) -> None:
        dispositivo = self._dispositivos.buscar_por_hash_de_token(hash_de_token(token)) if token else None
        self._rechazos.registrar(dispositivo.id if dispositivo else None, "fuera de esquema: " + ", ".join(campos)[:200])


class ResumirCalidad:
    """ND-03: cuántas Lecturas aceptó y rechazó cada Máquina, y por qué.

    La ventana se limita igual que la de Lecturas: el agregado revela actividad de la PYME.
    """

    def __init__(self, rechazos: RegistroDeRechazos):
        self._rechazos = rechazos

    def __call__(self, pyme_id: int, desde: datetime, hasta: datetime) -> list[CalidadDeMaquina]:
        if hasta <= desde or hasta - desde > VENTANA_MAXIMA:
            raise ConsultaNoPermitida("La ventana debe ser positiva y de 30 días como máximo.")
        return self._rechazos.calidad(pyme_id, desde, hasta)
