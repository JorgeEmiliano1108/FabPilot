"""Casos de uso de C-05. Leen lecturas SOLO por el puerto hacia C-06 (P-I02) y no tocan ninguna base."""
import json
import logging
import threading
import time
from datetime import datetime, timedelta, timezone
from collections.abc import Callable
from typing import TYPE_CHECKING, Literal

from .modelos import MaquinaAEvaluar, PuntajeDeRiesgo, ResultadoDeRiesgo

if TYPE_CHECKING:  # Solo para anotar tipos (ADR 0012).
    from ..puertos.salida import (AlmacenDeRiesgo, ModeloDeRiesgo, ProveedorDeLecturas,
                                  ProveedorDeMaquinas, PublicadorDeAlertas, RegistroDePredicciones,
                                  SolicitadorDeDiagnosticos)

VENTANA_DE_LECTURAS = timedelta(hours=6)  # 24 lecturas a 15 min; misma ventana del entrenamiento (model card)


class EvaluarMaquina:
    """RF-06: calcula el puntaje de una máquina y, si supera su umbral, crea la alerta (una sola vez por evaluación)."""

    def __init__(self, lecturas: "ProveedorDeLecturas", modelo: "ModeloDeRiesgo", alertas: "PublicadorDeAlertas", almacen: "AlmacenDeRiesgo",
                 ahora: Callable[[], datetime] = lambda: datetime.now(timezone.utc)):
        self._lecturas, self._modelo, self._alertas, self._almacen, self._ahora = lecturas, modelo, alertas, almacen, ahora

    def __call__(self, maquina: MaquinaAEvaluar, ahora: datetime | None = None) -> PuntajeDeRiesgo | None:
        """`ahora` es opcional: el lote fija una sola hora para todas las máquinas de su ventana.

        Devuelve `None` cuando no hay Lecturas en la ventana: una Máquina en Modo Básico no tiene
        Puntaje de riesgo. Guardar 0.0 significaría «sana» y confundiría ausencia con riesgo bajo
        (CONTEXT.md, DESIGN §6). El Modo Básico se declara en el panel, no se puntúa.
        """
        ahora = ahora or self._ahora()
        lecturas = self._lecturas.recientes(maquina.pyme_id, maquina.maquina_id, ahora - VENTANA_DE_LECTURAS, ahora)
        if not lecturas:
            return None
        valor = min(1.0, max(0.0, self._modelo.puntuar(lecturas)))
        puntaje = PuntajeDeRiesgo(
            pyme_id=maquina.pyme_id, maquina_id=maquina.maquina_id, valor=valor,
            umbral=maquina.umbral, calculado_en=ahora,
        )
        if puntaje.supera_el_umbral:
            puntaje.alerta_creada_id = self._alertas.crear(puntaje)
        self._almacen.guardar(puntaje)
        return puntaje


def _nivel(puntaje: PuntajeDeRiesgo) -> Literal["bajo", "medio", "alto"]:
    """Nivel relativo al umbral: bajo = no alerta; medio = algo sobre él; alto = al menos 25% por encima."""
    if not puntaje.supera_el_umbral or puntaje.sin_evidencia:
        return "bajo"
    if puntaje.umbral == 0 or puntaje.valor / puntaje.umbral >= 1.25:
        return "alto"
    return "medio"


def inicio_de_ventana(instante: datetime) -> datetime:
    """Ventana fija de 6 h: 00:00, 06:00, 12:00 o 18:00 UTC (misma clave para todos los lotes del periodo)."""
    instante = instante.astimezone(timezone.utc)
    return instante - timedelta(hours=instante.hour % 6, minutes=instante.minute,
                                seconds=instante.second, microseconds=instante.microsecond)


def _registrar_maquina_fallida(maquina: MaquinaAEvaluar, motivo: str) -> None:
    """Una máquina con error no tumba el lote, pero deja su motivo (sin mensajes ni credenciales)."""
    logging.getLogger("seguridad").warning(json.dumps({
        "evento": "maquina_no_evaluada", "motivo": motivo,
        "pyme_id": maquina.pyme_id, "maquina_id": maquina.maquina_id,
    }, ensure_ascii=False, sort_keys=True))


def _registrar_interrupcion(evaluadas: int, pendientes: int) -> None:
    logging.getLogger("seguridad").warning(json.dumps({
        "evento": "lote_interrumpido", "evaluadas": evaluadas, "pendientes": pendientes,
    }, ensure_ascii=False, sort_keys=True))


def _registrar_fallo(resultado: ResultadoDeRiesgo, motivo: str) -> None:
    """Evento de seguridad: ids y motivo, nunca un token, una clave ni el cuerpo de la respuesta."""
    logging.getLogger("seguridad").warning(json.dumps({
        "evento": "diagnostico_no_solicitado", "motivo": motivo,
        "pyme_id": resultado.pyme_id, "maquina_id": resultado.maquina_id, "alerta_id": resultado.alerta_creada_id,
    }, ensure_ascii=False, sort_keys=True))


class EvaluarLote:
    """RF-06 / ADR 0014: una interfaz (`evaluar`) para evaluar un lote y encadenar alerta y diagnóstico.

    Dentro de una ventana de 6 h cada máquina se evalúa una sola vez: repetir el lote no crea otra alerta
    ni otro diagnóstico. La deduplicación entre procesos requiere una clave de idempotencia en C-03 (fuera de C-05).
    """

    def __init__(self, evaluar: EvaluarMaquina, diagnosticos: "SolicitadorDeDiagnosticos | None" = None,
                 ahora: Callable[[], datetime] = lambda: datetime.now(timezone.utc), registro: "RegistroDePredicciones | None" = None,
                 presupuesto_s: float = 120.0, reloj: Callable[[], float] = time.monotonic):
        self._evaluar, self._diagnosticos, self._ahora, self._registro = evaluar, diagnosticos, ahora, registro
        self._presupuesto_s, self._reloj = presupuesto_s, reloj
        self._evaluadas: dict[tuple[int, int, datetime], ResultadoDeRiesgo] = {}
        # Dos lotes a la vez comparten caché y registro: el candado protege la comprobación y la escritura.
        self._candado = threading.Lock()

    def evaluar(self, maquinas: list[MaquinaAEvaluar], ahora: datetime | None = None) -> list[ResultadoDeRiesgo]:
        with self._candado:
            return self._evaluar_lote(maquinas, ahora)

    def _evaluar_lote(self, maquinas: list[MaquinaAEvaluar], ahora: datetime | None) -> list[ResultadoDeRiesgo]:
        instante = ahora or self._ahora()
        inicio = inicio_de_ventana(instante)
        # Las claves llevan la ventana: lo de ventanas pasadas nunca se reutiliza y solo ocupa memoria.
        for clave in [c for c in self._evaluadas if c[2] < inicio]:
            del self._evaluadas[clave]
        resultados: list[ResultadoDeRiesgo] = []
        arranque = self._reloj()
        for maquina in maquinas:
            if self._reloj() - arranque > self._presupuesto_s:
                _registrar_interrupcion(len(resultados), len(maquinas) - len(resultados))
                break
            clave = (maquina.pyme_id, maquina.maquina_id, inicio)
            if clave in self._evaluadas:
                resultados.append(self._evaluadas[clave])
                continue
            try:
                puntaje = self._evaluar(maquina, ahora=instante)
            except Exception as exc:  # una máquina no puede tumbar el lote ni el temporizador
                _registrar_maquina_fallida(maquina, type(exc).__name__)
                continue
            if puntaje is None:  # sin Lecturas: Modo Básico, no se registra ni se puntúa
                continue
            resultado = ResultadoDeRiesgo(
                id=f"R-{maquina.pyme_id}-{maquina.maquina_id}-{inicio.strftime('%Y%m%dT%H%M%SZ')}",  # inicio ya está en UTC
                pyme_id=puntaje.pyme_id, maquina_id=puntaje.maquina_id,
                puntaje=puntaje.valor, umbral=puntaje.umbral, nivel=_nivel(puntaje),
                sin_evidencia=puntaje.sin_evidencia, alerta_creada_id=puntaje.alerta_creada_id,
            )
            # DT-117: sin solicitador no hay petición directa; C-04 reclama el diagnóstico en el outbox de C-03 (ADR 0061).
            if resultado.alerta_creada_id is not None and self._diagnosticos is not None:
                try:
                    resultado.diagnostico_id = self._diagnosticos.solicitar(
                        pyme_id=resultado.pyme_id, maquina_id=resultado.maquina_id, alerta_id=resultado.alerta_creada_id)
                except Exception:  # fallar cerrado: un fallo de C-04 no rompe el lote ni se propaga al temporizador
                    _registrar_fallo(resultado, "error_de_red")
            if self._registro is not None:
                self._registro.registrar(resultado)
            self._evaluadas[clave] = resultado
            resultados.append(resultado)
        return resultados


class DispararLote:
    """Módulo profundo del temporizador (ADR 0014): una sola operación sin argumentos.

    El temporizador no sabe qué máquinas hay ni con qué umbral: C-03 se lo dice a C-05 y
    C-05 evalúa. Así el disparo no acopla al borde con el dominio ni con la base.
    """

    def __init__(self, maquinas: "ProveedorDeMaquinas", evaluar: EvaluarLote):
        self._maquinas, self._evaluar = maquinas, evaluar

    def __call__(self) -> list[ResultadoDeRiesgo]:
        return self._evaluar.evaluar(self._maquinas.listar())


class ConsultarRiesgo:
    """T-02 (consultar_riesgo): lee el último puntaje de UNA máquina."""

    def __init__(self, almacen: "AlmacenDeRiesgo"):
        self._almacen = almacen

    def __call__(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None:
        return self._almacen.obtener(pyme_id, maquina_id)
