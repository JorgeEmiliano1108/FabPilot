"""EjecutarDiagnostico: orquesta una ejecución con topes, traza SIEMPRE y datos personales enmascarados."""
import logging
import time
import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .controlador import ControlDeEjecucion
from .errores import CitaInventada, LimiteExcedido
from .modelos import ContextoDeAlerta, Diagnostico, EstadoDiagnostico, ResultadoDeEjecucion
from .privacidad import enmascarar, enmascarar_texto

if TYPE_CHECKING:  # Solo para anotar tipos (ADR 0012).
    from ..puertos.salida import EjecutorDeGrafo, RegistroDeDiagnosticos, Trazador

registro = logging.getLogger(__name__)


class EjecutarDiagnostico:
    def __init__(self, ejecutor: "EjecutorDeGrafo", trazador: "Trazador", fabrica_de_herramientas: Callable[..., Any], *, registro: "RegistroDeDiagnosticos",
                 fabrica_de_control: Callable[..., ControlDeEjecucion] = ControlDeEjecucion,
                 nombres_a_enmascarar: Callable[[int], frozenset[str]] = lambda pyme_id: frozenset()):
        self._ejecutor, self._trazador, self._herramientas, self._control, self._nombres = ejecutor, trazador, fabrica_de_herramientas, fabrica_de_control, nombres_a_enmascarar
        self._registro = registro

    def __call__(self, contexto: ContextoDeAlerta, traza_id: str | None = None) -> ResultadoDeEjecucion:
        traza_id = traza_id or uuid.uuid4().hex
        inicio = time.monotonic()
        etapas: list[str] = []
        if self._informar(contexto, traza_id, "leyendo_datos"):
            etapas.append("leyendo_datos")
        control, herramientas = self._control(), self._herramientas(contexto)
        resultado: ResultadoDeEjecucion
        try:
            resultado = self._ejecutor.ejecutar(contexto, herramientas, control, traza_id)
        except LimiteExcedido as e:
            resultado = ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.INCOMPLETO), pasos=control.pasos, traza_id=traza_id, motivo_de_corte=e.motivo)
        except CitaInventada:
            resultado = ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.INCOMPLETO), pasos=control.pasos, traza_id=traza_id, motivo_de_corte="el modelo citó datos que no existen")
        except Exception:  # el proveedor falló, no está configurado, etc.: nunca una orden a medias (A10:2025)
            registro.exception("Falló la ejecución de agentes")
            resultado = ResultadoDeEjecucion(diagnostico=Diagnostico(estado=EstadoDiagnostico.INCOMPLETO), pasos=control.pasos, traza_id=traza_id, motivo_de_corte="error al ejecutar")
        resultado = resultado.model_copy(update={"duracion_ms": int((time.monotonic() - inicio) * 1000)})
        if self._informar(contexto, traza_id, "redactando"):
            etapas.append("redactando")
        # RNF-06: la respuesta al núcleo (y de ahí a la app) no puede traer nombres de personas.
        causa = resultado.diagnostico.causa_probable
        if causa:
            resultado.diagnostico.causa_probable = enmascarar_texto(causa, self._nombres(contexto.pyme_id))
        if self._informar(contexto, traza_id, "persistiendo"):
            etapas.append("persistiendo")
        try:
            self._registro.guardar(
                pyme_id=contexto.pyme_id, maquina_id=contexto.maquina_id, alerta_id=contexto.alerta_id,
                diagnostico=resultado.diagnostico, traza_id=resultado.traza_id,
            )
        except Exception:
            registro.exception("diagnostico_no_persistido: no se pudo entregar el diagnóstico a C-03")
            resultado = resultado.model_copy(update={"persistido": False})
        self._trazar(contexto, resultado, herramientas.llamadas, etapas)
        return resultado

    def _informar(self, contexto: ContextoDeAlerta, traza_id: str, etapa: str) -> bool:
        """F1: el progreso es observabilidad; un fallo de C-03 nunca rompe el grafo."""
        try:
            self._registro.informar_etapa(
                pyme_id=contexto.pyme_id, maquina_id=contexto.maquina_id, alerta_id=contexto.alerta_id,
                traza_id=traza_id, etapa=etapa,
            )
        except Exception:
            registro.warning("progreso_no_informado: no se pudo avisar de la etapa %s", etapa)
            return False
        return True

    def _trazar(self, contexto: ContextoDeAlerta, resultado: ResultadoDeEjecucion, llamadas: Any, etapas: list[str]) -> None:
        """RNF-06: 100 % de ejecuciones trazadas, solo IDs y datos técnicos, con datos personales enmascarados."""
        traza = {
            "traza_id": resultado.traza_id, "pyme_id": contexto.pyme_id, "maquina_id": contexto.maquina_id, "alerta_id": contexto.alerta_id,
            "estado": resultado.diagnostico.estado.value, "pasos": resultado.pasos, "etapas": etapas,
            "motivo_de_corte": resultado.motivo_de_corte,
            "causa_probable": resultado.diagnostico.causa_probable, "evidencia": resultado.diagnostico.evidencia,
            "herramientas": [f"{a}:{t}" for a, t in llamadas],
        }
        try:
            self._trazador.registrar(enmascarar(traza, self._nombres(contexto.pyme_id)))
        except Exception:
            registro.exception("No se pudo registrar la traza")  # no se oculta: queda en logs (la brecha se vería en P-A04)
