"""Importar el historial de paros desde un CSV (RF-18, ADR 0020, PL-32). Dos pasos sobre el MISMO archivo: la vista previa no escribe nada y la
confirmación escribe los paros nuevos y una entrada de bitácora en una sola transacción, solo si el archivo es el que se previsualizó (huella).
La validación del archivo es pura (`importacion.py`); aquí solo se cruza con la PYME de quien importa y con lo que ya existe."""
import hashlib
from dataclasses import dataclass, field

from django.db import IntegrityError, transaction

from aplicaciones.activos.models import Maquina
from aplicaciones.bitacora.models import Entrada

from . import importacion
from .models import Paro

LIMITE_DE_ERRORES_LISTADOS = 100   # [meta propuesta] la respuesta no crece con el archivo; `errores_total` da la cuenta completa


class ArchivoInvalido(Exception):
    """El archivo entero se rechaza (cabecera, tamaño, codificación…)."""

    def __init__(self, errores):
        super().__init__(errores[0].motivo)
        self.errores = errores


class ArchivoCambiado(Exception):
    """La confirmación trae un archivo distinto del que se previsualizó."""


class ImportacionEnConflicto(Exception):
    """Otra importación del mismo archivo ganó la carrera (restricción única de `uuid_cliente`)."""


@dataclass
class Resumen:
    huella: str
    nuevas: int
    ya_existentes: int
    importadas: int
    confirmada: bool
    errores: list = field(default_factory=list)
    errores_total: int = 0


def huella_de(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def _preparar(pyme, contenido: bytes):
    resultado = importacion.validar(contenido, frozenset(Maquina.objects.de(pyme).values_list("nombre", flat=True)))
    if resultado.validas == [] and any(e.numero in (0, 1) for e in resultado.errores):
        raise ArchivoInvalido(resultado.errores)
    uuids = {f.numero: f.uuid_de(pyme.pk) for f in resultado.validas}
    ya = set(Paro.objects.de(pyme).filter(uuid_cliente__in=uuids.values()).values_list("uuid_cliente", flat=True))
    # Un paro registrado desde la app tiene otro UUID: se reconoce por máquina, tipo e inicio.
    inicios = {f.inicio for f in resultado.validas}
    por_clave = {(m, t, i) for m, t, i in Paro.objects.de(pyme).filter(inicio__in=inicios).values_list("maquina__nombre", "tipo", "inicio")}
    nuevas, existentes = [], 0
    for f in resultado.validas:
        if uuids[f.numero] in ya or (f.maquina, f.tipo, f.inicio) in por_clave:
            existentes += 1
        else:
            nuevas.append(f)
    return resultado, nuevas, existentes


def _resumen(resultado, nuevas, existentes, huella, importadas, confirmada) -> Resumen:
    listados = [{"fila": e.numero, "columna": e.columna, "motivo": e.motivo} for e in resultado.errores[:LIMITE_DE_ERRORES_LISTADOS]]
    return Resumen(huella=huella, nuevas=len(nuevas), ya_existentes=existentes, importadas=importadas, confirmada=confirmada,
                   errores=listados, errores_total=len(resultado.errores))


def previsualizar(*, pyme, contenido: bytes) -> Resumen:
    resultado, nuevas, existentes = _preparar(pyme, contenido)
    return _resumen(resultado, nuevas, existentes, huella_de(contenido), 0, False)


def confirmar(*, pyme, usuario, contenido: bytes, huella: str) -> Resumen:
    """Escribe los paros nuevos y una entrada de bitácora, o nada. La huella debe ser la del archivo recibido."""
    real = huella_de(contenido)
    if huella != real:
        raise ArchivoCambiado()
    resultado, nuevas, existentes = _preparar(pyme, contenido)
    if not nuevas:
        return _resumen(resultado, nuevas, existentes, real, 0, True)    # nada que escribir: ni paros ni bitácora
    maquinas = {m.nombre: m for m in Maquina.objects.de(pyme)}
    try:
        with transaction.atomic():
            Paro.objects.bulk_create([
                Paro(pyme=pyme, maquina=maquinas[f.maquina], inicio=f.inicio, fin=f.fin, tipo=f.tipo, causa=f.causa,
                     uuid_cliente=f.uuid_de(pyme.pk), captured_at=f.inicio, registrado_por=usuario)
                for f in nuevas
            ])
            Entrada.objects.create(pyme=pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario,
                                   accion=f"importar historial de paros ({len(nuevas)})", referencia="importacion:" + real[:16])
    except IntegrityError:
        raise ImportacionEnConflicto() from None
    return _resumen(resultado, nuevas, existentes, real, len(nuevas), True)
