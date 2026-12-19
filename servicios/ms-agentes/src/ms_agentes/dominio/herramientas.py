"""Herramientas T-01 a T-05 con sus límites fijados en código (Matriz §6.3).

El modelo NUNCA elige la PYME, la máquina ni la alerta: `HerramientasDeAlerta` las trae del contexto, por eso ningún método los
recibe. Cada agente solo puede usar sus herramientas (Matriz §2.2). Ninguna herramienta aprueba, edita, borra ni envía (LLM06).
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from .errores import BorradorYaCreado, ConsultaFueraDeLimites, HerramientaNoPermitida
from .limites import HISTORIAL_MAXIMO_PAROS, MAX_CANTIDAD_BORRADOR, VENTANA_MAXIMA_LECTURAS
from .modelos import ContextoDeAlerta, FichaTecnica, FragmentoDeConocimiento, LecturaResumen, ParoResumen, Repuesto, Riesgo

if TYPE_CHECKING:  # Solo para anotar tipos (ADR 0012).
    from ..puertos.salida import (BuscadorDeConocimiento, BuscadorDeFichas, BuscadorDeRepuestos, ConsultorDeRiesgo,
                                  CreadorDeBorradores, LectorDeHistorialParos, LectorDeLecturas)

HERRAMIENTAS_POR_AGENTE: dict[str, frozenset[str]] = {
    "AG-01": frozenset(),                      # Supervisor: sin herramientas
    "AG-02": frozenset({"T-01"}),              # Monitor
    "AG-03": frozenset({"T-02", "T-03"}),      # Diagnóstico
    "AG-04": frozenset({"T-04", "T-05"}),      # Abastecimiento
    "AG-05": frozenset({"T-06", "T-07"}),      # Conocimiento de máquina (ADR 0031/0044)
}


def _ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class PuertosDeHerramientas:
    """DT-79: los puertos de salida de T-01 a T-07 y el reloj, fijados una vez al arrancar.

    `para(contexto)` da las herramientas de UNA alerta: el contexto (PYME, máquina, alerta) y el tope de
    un borrador viven en `HerramientasDeAlerta`, nunca aquí, así que los mismos puertos sirven a todas.
    """
    lecturas: "LectorDeLecturas"
    riesgo: "ConsultorDeRiesgo"
    paros: "LectorDeHistorialParos"
    repuestos: "BuscadorDeRepuestos"
    borradores: "CreadorDeBorradores"
    fichas: "BuscadorDeFichas | None" = None
    conocimiento: "BuscadorDeConocimiento | None" = None
    ahora: Callable[[], datetime] = field(default=_ahora_utc)

    def para(self, contexto: ContextoDeAlerta) -> "HerramientasDeAlerta":
        return HerramientasDeAlerta(contexto, self)


class HerramientasDeAlerta:
    def __init__(self, contexto: ContextoDeAlerta, puertos: PuertosDeHerramientas):
        self._ctx = contexto
        self._lecturas, self._riesgo, self._paros = puertos.lecturas, puertos.riesgo, puertos.paros
        self._repuestos, self._borradores, self._ahora = puertos.repuestos, puertos.borradores, puertos.ahora
        self._fichas, self._conocimiento = puertos.fichas, puertos.conocimiento
        self._borrador_creado = False
        self.llamadas: list[tuple[str, str]] = []  # (agente, herramienta): insumo de la bitácora (RF-11)

    def _autorizar(self, agente: str, herramienta: str) -> None:
        if herramienta not in HERRAMIENTAS_POR_AGENTE.get(agente, frozenset()):
            raise HerramientaNoPermitida(f"{agente} no puede usar {herramienta}.")
        self.llamadas.append((agente, herramienta))

    def t01_leer_lecturas(self, agente: str, ventana: timedelta = timedelta(hours=24)) -> list[LecturaResumen]:
        self._autorizar(agente, "T-01")
        if not timedelta(0) < ventana <= VENTANA_MAXIMA_LECTURAS:
            raise ConsultaFueraDeLimites("T-01: la ventana debe ser positiva y de 30 días como máximo.")
        ahora = self._ahora()
        return self._lecturas.leer(self._ctx.pyme_id, self._ctx.maquina_id, ahora - ventana, ahora)

    def t02_consultar_riesgo(self, agente: str) -> Riesgo | None:
        self._autorizar(agente, "T-02")
        return self._riesgo.consultar(self._ctx.pyme_id, self._ctx.maquina_id)

    def t03_leer_historial_paros(self, agente: str, antiguedad: timedelta = HISTORIAL_MAXIMO_PAROS) -> list[ParoResumen]:
        self._autorizar(agente, "T-03")
        if not timedelta(0) < antiguedad <= HISTORIAL_MAXIMO_PAROS:
            raise ConsultaFueraDeLimites("T-03: el historial es de 12 meses como máximo.")
        return self._paros.leer(self._ctx.pyme_id, self._ctx.maquina_id, self._ahora() - antiguedad)

    def t04_buscar_repuesto(self, agente: str, texto: str) -> list[Repuesto]:
        self._autorizar(agente, "T-04")
        return self._repuestos.buscar(self._ctx.pyme_id, texto[:80])  # solo el catálogo de la PYME de la alerta

    def t05_crear_borrador_orden(self, agente: str, repuesto_id: int, cantidad: int) -> str:
        """Crea un borrador en estado «borrador». El estado es fijo y el monto lo revalida C-03 contra el límite de la PYME."""
        self._autorizar(agente, "T-05")
        if self._borrador_creado:
            raise BorradorYaCreado("T-05: ya se creó un borrador para esta alerta.")
        if not 1 <= cantidad <= MAX_CANTIDAD_BORRADOR:
            raise ConsultaFueraDeLimites("T-05: cantidad fuera de rango.")
        borrador_id = self._borradores.crear(self._ctx.pyme_id, self._ctx.alerta_id, repuesto_id, cantidad)
        self._borrador_creado = True
        return borrador_id

    def t06_consultar_ficha(self, agente: str) -> FichaTecnica | None:
        """ADR 0031: la marca y el modelo los fija la Máquina del contexto, nunca el modelo.

        Sin ficha aprobada no se inventa nada: el diagnóstico sigue siendo válido con
        lecturas y paros. `numero_serie` nunca cruza este seam (RNF-06).
        """
        self._autorizar(agente, "T-06")
        if self._fichas is None:
            return None
        marca, modelo = self._ctx.metadatos.marca, self._ctx.metadatos.modelo
        if not marca or not modelo:
            return None
        return self._fichas.buscar(marca, modelo, self._ctx.pyme_id)

    def t07_buscar_conocimiento(self, agente: str) -> list[FragmentoDeConocimiento]:
        """T-07 (ADR 0044): solo Fragmentos aprobados, con marca y modelo de la Máquina del contexto."""
        self._autorizar(agente, "T-07")
        if self._conocimiento is None:
            return []
        marca, modelo = self._ctx.metadatos.marca, self._ctx.metadatos.modelo
        if not marca or not modelo:
            return []
        return self._conocimiento.buscar(pyme_id=self._ctx.pyme_id, marca=marca, modelo=modelo,
                                         consulta=f"{marca} {modelo}")
