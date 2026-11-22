"""Casos de uso de C-06. Dependen de puertos (Protocol), nunca de adaptadores."""
import hashlib
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from .errores import ConsultaNoPermitida, DispositivoDesconocido, TokenDeOtroDispositivo
from .modelos import Lectura, LecturaEntrante

if TYPE_CHECKING:  # Solo para anotar tipos: en ejecución el dominio no importa `puertos` (ADR 0012).
    from ..puertos.salida import RegistroDeRechazos, RepositorioDispositivos, RepositorioLecturas

VENTANA_MAXIMA = timedelta(days=30)  # [meta propuesta] misma ventana que T-01 (Matriz §6.3)
LIMITE_MAXIMO_FILAS = 5000  # [Supuesto]
EDAD_MAXIMA_LECTURA = timedelta(days=1)  # DT-68 [Supuesto]: una lectura con más antigüedad no entra al análisis.


def hash_de_token(token: str) -> str:
    """Los tokens de dispositivo (SA-05) solo se guardan como hash."""
    return hashlib.sha256(token.encode()).hexdigest()


class RecibirLectura:
    def __init__(self, dispositivos: RepositorioDispositivos, lecturas: RepositorioLecturas, rechazos: RegistroDeRechazos):
        self._dispositivos, self._lecturas, self._rechazos = dispositivos, lecturas, rechazos

    def __call__(self, token: str, lectura: LecturaEntrante) -> Lectura:
        dispositivo = self._dispositivos.buscar_por_hash_de_token(hash_de_token(token))
        if dispositivo is None:
            self._rechazos.registrar(None, "token de dispositivo desconocido")
            raise DispositivoDesconocido()
        if dispositivo.id != lectura.dispositivo_id:
            self._rechazos.registrar(dispositivo.id, "token de otro dispositivo")
            raise TokenDeOtroDispositivo()
        ahora = datetime.now(timezone.utc)
        if lectura.marca_de_tiempo < ahora - EDAD_MAXIMA_LECTURA or lectura.marca_de_tiempo > ahora + timedelta(minutes=5):
            self._rechazos.registrar(dispositivo.id, "marca de tiempo fuera de rango")
            raise ConsultaNoPermitida("La marca de tiempo está fuera del rango permitido.")
        return self._lecturas.guardar(dispositivo, lectura)


class ConsultarLecturas:
    def __init__(self, lecturas: RepositorioLecturas):
        self._lecturas = lecturas

    def __call__(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int) -> list[Lectura]:
        if hasta <= desde or hasta - desde > VENTANA_MAXIMA:
            raise ConsultaNoPermitida("La ventana debe ser positiva y de 30 días como máximo.")
        if not 1 <= limite <= LIMITE_MAXIMO_FILAS:
            raise ConsultaNoPermitida(f"El límite debe estar entre 1 y {LIMITE_MAXIMO_FILAS}.")
        return self._lecturas.listar(pyme_id, maquina_id, desde, hasta, limite)


class RegistrarRechazoDeEsquema:
    """RF-04: una lectura fuera de esquema (422) deja registro. No se guarda el contenido recibido, solo qué campos fallaron."""

    def __init__(self, dispositivos: RepositorioDispositivos, rechazos: RegistroDeRechazos):
        self._dispositivos, self._rechazos = dispositivos, rechazos

    def __call__(self, token: str | None, campos: list[str]) -> None:
        dispositivo = self._dispositivos.buscar_por_hash_de_token(hash_de_token(token)) if token else None
        self._rechazos.registrar(dispositivo.id if dispositivo else None, "fuera de esquema: " + ", ".join(campos)[:200])
