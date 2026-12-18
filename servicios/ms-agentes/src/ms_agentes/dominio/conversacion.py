"""ADR 0052 · Conversación de solo lectura con el Asistente de IA.

No llama a T-04 ni a T-05: no propone repuestos, no crea Borradores, no aprueba
y no paga. Toda cita debe pertenecer al conjunto recuperado en esta respuesta.
"""
import logging
import re
import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .modelos import (CitaDeConversacion, ContextoDeConversacion, EstadoDeConversacion,
                      RespuestaDeConversacion)
from .privacidad import enmascarar, enmascarar_texto
from .texto_publico import sanear_para_mostrar

if TYPE_CHECKING:  # ADR 0012: solo para anotar tipos.
    from ..puertos.salida import ModeloDeConversacion, Trazador

registro = logging.getLogger(__name__)

ACCIONES = re.compile(
    r"(?i)\b(aprobar|aprueba|apruebe|rechazar|rechaza|rechace|pagar|paga|pague|comprar|compra|"
    r"enviar|envía|crear|crea|borrador|orden)\b"
)
# Forma de las referencias del dominio (L-20481, M-11#p14, F-12, C-7, P-318): nada más es citable.
REFERENCIA = re.compile(r"^[A-Z]{1,2}-\d{1,12}(#p\d{1,6})?$")
NEGACION = ("No puedo aprobar, rechazar, pagar ni crear una orden. "
            "Usa la pantalla de Borradores: la decisión es de una persona.")
SIN_EVIDENCIA = "Sin evidencia suficiente para responder sobre esta Máquina."


class ResponderConversacion:
    def __init__(self, *, lecturas: Callable[..., Any], riesgo: Callable[..., Any], paros: Callable[..., Any], ficha: Callable[..., Any],
                 conocimiento: Callable[..., Any], modelo: "ModeloDeConversacion", trazador: "Trazador",
                 nombres_a_enmascarar: Callable[[int], frozenset[str]] = lambda pyme_id: frozenset()):
        self._lecturas, self._riesgo, self._paros = lecturas, riesgo, paros
        self._ficha, self._conocimiento = ficha, conocimiento
        self._modelo, self._trazador, self._nombres = modelo, trazador, nombres_a_enmascarar

    def __call__(self, contexto: ContextoDeConversacion, traza_id: str | None = None) -> RespuestaDeConversacion:
        traza_id = traza_id or uuid.uuid4().hex
        nombres = self._nombres(contexto.pyme_id)
        if ACCIONES.search(contexto.pregunta):
            return self._cerrar(contexto, traza_id, NEGACION, [], EstadoDeConversacion.COMPLETO, [], nombres)

        evidencia, citas = self._reunir(contexto)
        if not evidencia and contexto.diagnostico is None:
            return self._cerrar(contexto, traza_id, SIN_EVIDENCIA, [],
                                EstadoDeConversacion.SIN_EVIDENCIA_SUFICIENTE, [], nombres)

        permitidas = {c.referencia for c in citas}
        datos = {
            "historial": contexto.historial[-6:],
            "pregunta": contexto.pregunta,
            "evidencia": evidencia,
            "diagnostico": contexto.diagnostico.model_dump() if contexto.diagnostico else None,
            "citas_permitidas": sorted(permitidas),
        }
        # El LLM ve lo mismo que vería un tercero: nombres, correos y teléfonos enmascarados (DT-92).
        datos = enmascarar(datos, nombres)
        try:
            propuesta = self._modelo.responder_conversacion(datos)
        except Exception:
            registro.exception("conversacion_modelo_no_disponible")
            return self._cerrar(contexto, traza_id, "El Asistente no está disponible ahora.", [],
                                EstadoDeConversacion.INCOMPLETO, citas, nombres)
        usadas = [str(c) for c in propuesta.citas]
        if any(c not in permitidas for c in usadas):
            return self._cerrar(contexto, traza_id, "No puedo responder con la evidencia disponible.", [],
                                EstadoDeConversacion.INCOMPLETO, citas, nombres)
        por_referencia = {c.referencia: c for c in citas}
        return self._cerrar(contexto, traza_id, propuesta.respuesta,
                            [por_referencia[c] for c in usadas], EstadoDeConversacion.COMPLETO, citas, nombres)

    def _seguro(self, herramienta: str, funcion: Callable[..., Any], *args: Any, defecto: Any) -> Any:
        """Una herramienta caída o mal cableada degrada la evidencia, no la conversación (DT-91)."""
        try:
            return funcion(*args)
        except Exception:
            registro.exception("conversacion_herramienta_fallida", extra={"herramienta": herramienta})
            return defecto

    def _reunir(self, contexto: ContextoDeConversacion) -> tuple[list[dict[str, Any]], list[CitaDeConversacion]]:
        evidencia: list[dict[str, Any]] = []
        citas: list[CitaDeConversacion] = []
        if contexto.diagnostico is not None:
            # La evidencia del Diagnóstico ya fue validada por C-04 al generarlo: es citable aquí.
            for item in contexto.diagnostico.evidencia[-20:]:
                referencia = str(item.get("referencia") or "")
                if not REFERENCIA.fullmatch(referencia):
                    continue  # el cuerpo no define qué es citable (DT-92)
                tipo = str(item.get("tipo") or "diagnostico")
                resumen = str(item.get("resumen") or "")
                pagina = item.get("pagina")
                evidencia.append({"referencia": referencia, "tipo": tipo, "texto": resumen})
                citas.append(CitaDeConversacion(
                    referencia=referencia, tipo=tipo, resumen=resumen[:200],
                    fuente=str(item.get("fuente") or "")[:120],
                    pagina=pagina if isinstance(pagina, int) else None))
        for lectura in self._seguro("T-01", self._lecturas, contexto.pyme_id, contexto.maquina_id, defecto=[]):
            evidencia.append({"referencia": lectura.id, "tipo": "lectura", "texto": str(lectura.valores)})
            citas.append(CitaDeConversacion(referencia=lectura.id, tipo="lectura", resumen=str(lectura.valores)))
        for paro in self._seguro("T-03", self._paros, contexto.pyme_id, contexto.maquina_id, defecto=[]):
            evidencia.append({"referencia": paro.id, "tipo": "paro", "texto": f"{paro.tipo}: {paro.causa}"})
            citas.append(CitaDeConversacion(referencia=paro.id, tipo="paro", resumen=paro.causa))  # DT-110: la fecha del paro no viaja (el modelo no tiene el campo)
        if contexto.contexto_estable:
            estable = contexto.contexto_estable
            referencia = str(estable.get("referencia") or "F-0")
            evidencia.append({"referencia": referencia, "tipo": "ficha",
                              "texto": str(estable.get("texto") or "")[:2000],
                              "hash": estable.get("hash", "")})
            citas.append(CitaDeConversacion(referencia=referencia, tipo="ficha",
                                            fuente=str(estable.get("fuente") or "")))
        else:
            ficha = (self._seguro("T-06", self._ficha, contexto.marca, contexto.modelo, contexto.pyme_id, defecto=None)
                     if contexto.marca and contexto.modelo else None)
            if ficha is not None:
                referencia = f"F-{ficha.id}" if ficha.id else "F-0"
                evidencia.append({"referencia": referencia, "tipo": "ficha", "texto": ficha.markdown[:2000]})
                citas.append(CitaDeConversacion(referencia=referencia, tipo="ficha", resumen=ficha.uso_previsto[:200]))
        riesgo = self._seguro("T-02", self._riesgo, contexto.pyme_id, contexto.maquina_id, defecto=None)
        if riesgo is not None:
            evidencia.append({"referencia": "riesgo", "tipo": "riesgo",
                              "texto": f"Puntaje {riesgo.valor:.2f}, umbral {riesgo.umbral:.2f}"})
        for fragmento in self._seguro("T-07", self._conocimiento, contexto.pyme_id, contexto.marca,
                                      contexto.modelo, contexto.pregunta, defecto=[]):
            referencia = f"M-{fragmento.documento_id}#p{fragmento.pagina}"
            evidencia.append({"referencia": referencia, "tipo": "manual", "texto": fragmento.texto[:2000]})
            citas.append(CitaDeConversacion(referencia=referencia, tipo="manual",
                                            resumen=fragmento.texto[:200], fuente=fragmento.fuente,
                                            pagina=fragmento.pagina))
        return evidencia, citas

    def _cerrar(self, contexto: ContextoDeConversacion, traza_id: str, texto: str, citas: list[CitaDeConversacion],
                estado: EstadoDeConversacion, permitidas: list[CitaDeConversacion], nombres: frozenset[str]) -> RespuestaDeConversacion:
        respuesta = sanear_para_mostrar(enmascarar_texto(texto, nombres)) or ""
        self._trazador.registrar(enmascarar({
            "traza_id": traza_id, "pyme_id": contexto.pyme_id, "maquina_id": contexto.maquina_id,
            "alerta_id": contexto.alerta_id, "mantenimiento_id": contexto.mantenimiento_id,
            "estado": estado.value, "pregunta": contexto.pregunta, "respuesta": respuesta,
            "citas": [c.referencia for c in citas], "citas_disponibles": [c.referencia for c in permitidas],
        }, nombres))
        return RespuestaDeConversacion(estado=estado, respuesta=respuesta, citas=citas, traza_id=traza_id)
