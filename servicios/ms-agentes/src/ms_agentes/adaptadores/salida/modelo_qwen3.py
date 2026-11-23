"""E-01: adaptador del modelo elegido, Qwen3-4B en cuantización Q4_K_M (ADR 0026).

Habla con un servidor de inferencia local compatible con `/v1/chat/completions`. La instrucción fija y el dato
delimitado los construye el dominio (`peticion_al_modelo`); aquí solo se añade el formato JSON esperado, se aplica
el presupuesto restante y se valida la salida antes de que cruce el puerto (LLM05, LLM09, API10).
"""
import json

import httpx

from ...dominio.destinos import destino_permitido
from ...dominio.errores import RespuestaDeModeloInvalida, ServidorNoDisponible
from ...dominio.modelos import PropuestaDeDiagnostico, PropuestaDeRepuesto, Repuesto
from ...dominio.presupuesto import presupuesto_actual

FORMATO_DIAGNOSTICO = (
    'Responde solo con un objeto JSON: {"causa_probable": "texto breve", "ids_citados": ["L-...", "P-..."], '
    '"sin_evidencia_suficiente": false}. Si los datos no bastan para explicar la alerta, responde '
    '{"causa_probable": "", "ids_citados": [], "sin_evidencia_suficiente": true}. Solo cita IDs presentes en el dato.'
)
FORMATO_REPUESTO = (
    'Responde solo con un objeto JSON: {"repuesto_id": <id del candidato>, "cantidad": <entero >= 1>}, '
    'o null si ningún candidato es adecuado. No elijas un id que no esté en la lista.'
)


class ModeloQwen3:
    """Puerto `ModeloDeLenguaje` sobre un servidor de inferencia propio."""

    def __init__(self, url_base: str, nombre: str = "qwen3-4b-q4_k_m", cliente: httpx.Client | None = None):
        destino_permitido(url_base)  # DT-47: la dirección nunca puede venir de un dato del usuario
        self._nombre = nombre
        self._http = cliente or httpx.Client(base_url=url_base.rstrip("/"), timeout=60.0, follow_redirects=False)
        self.tokens_ultima_llamada = 0

    @staticmethod
    def _mensajes(contexto: dict, formato: str, extra: tuple[dict, ...] = ()) -> list[dict]:
        base = [
            {"role": "system", "content": contexto["sistema"]},
            {"role": "system", "content": formato},
            {"role": "user", "content": contexto["usuario"]},
        ]
        return base + list(extra)

    def _completar(self, contexto: dict, formato: str, extra: tuple[dict, ...] = ()) -> object:
        presupuesto = presupuesto_actual()
        max_tokens = presupuesto.tokens if presupuesto else 512
        timeout = presupuesto.segundos if presupuesto and presupuesto.segundos > 0 else 60.0
        cuerpo = {
            "model": self._nombre,
            "messages": self._mensajes(contexto, formato, extra),
            "temperature": 0,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }
        try:
            respuesta = self._http.post("/v1/chat/completions", json=cuerpo, timeout=timeout)
            respuesta.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise ServidorNoDisponible("E-01", e.response.status_code) from None
        except httpx.RequestError:
            raise ServidorNoDisponible("E-01") from None
        try:
            datos = respuesta.json()
            contenido = datos["choices"][0]["message"]["content"]
            self.tokens_ultima_llamada = int(datos.get("usage", {}).get("completion_tokens", 0) or 0)
        except (KeyError, IndexError, TypeError, ValueError):
            raise RespuestaDeModeloInvalida("el servidor no devolvió una finalización con uso de tokens") from None
        try:
            return json.loads(contenido)
        except (json.JSONDecodeError, TypeError):
            raise RespuestaDeModeloInvalida("la respuesta del modelo no es JSON válido") from None

    def diagnosticar(self, contexto: dict) -> PropuestaDeDiagnostico:
        return PropuestaDeDiagnostico.model_validate(self._completar(contexto, FORMATO_DIAGNOSTICO))

    def elegir_repuesto(self, contexto: dict, candidatos: list[Repuesto]) -> PropuestaDeRepuesto | None:
        if not candidatos:
            self.tokens_ultima_llamada = 0
            return None
        lista = [c.model_dump() for c in candidatos]
        extra = ({"role": "user", "content": "Candidatos del catálogo: " + json.dumps(lista, ensure_ascii=False)},)
        respuesta = self._completar(contexto, FORMATO_REPUESTO, extra)
        if respuesta is None:
            return None
        propuesta = PropuestaDeRepuesto.model_validate(respuesta)
        if propuesta.repuesto_id not in {c.id for c in candidatos}:
            return None
        return propuesta
