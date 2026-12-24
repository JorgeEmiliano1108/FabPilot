# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""DT-30: verifica lo que hace un falso (o un cliente) contra el OpenAPI publicado en `docs/contratos/`.

Solo para pruebas. Comprueba, sin dependencias nuevas: que la ruta y el método existen (con parámetros de ruta), que los parámetros de
consulta enviados están declarados y los requeridos no faltan, que el cuerpo enviado y la respuesta devuelta cumplen su esquema (tipos,
campos requeridos y campos de más) y que el estado devuelto está declarado. `verificar` devuelve la lista de discrepancias; vacía = conforme.
Acepta contratos JSON o YAML (para YAML hace falta `yaml`, que ya traen C-03 y los servicios que lo usan)."""
import json
import re
from pathlib import Path
from typing import Any

TIPOS = {
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
    "null": lambda v: v is None,
}


class ContratoOpenApi:
    def __init__(self, ruta: str | Path):
        texto = Path(ruta).read_text(encoding="utf-8")
        if str(ruta).endswith((".yaml", ".yml")):
            import yaml
            self._doc: dict[str, Any] = yaml.safe_load(texto)
        else:
            self._doc = json.loads(texto)
        self._rutas = [(self._patron(r), r, ops) for r, ops in self._doc["paths"].items()]

    @staticmethod
    def _patron(ruta: str) -> re.Pattern[str]:
        return re.compile("^" + re.sub(r"\\\{[^}]+\\\}", "[^/]+", re.escape(ruta)) + "$")

    def _resolver(self, esquema: dict[str, Any]) -> dict[str, Any]:
        while "$ref" in esquema:
            nodo: Any = self._doc
            for parte in esquema["$ref"].removeprefix("#/").split("/"):
                nodo = nodo[parte]
            esquema = nodo
        return esquema

    def verificar(self, metodo: str, ruta: str, consulta: dict[str, str], cuerpo: Any, estado: int, respuesta: Any) -> list[str]:
        operacion = next((ops.get(metodo.lower()) for patron, _, ops in self._rutas if patron.match(ruta)), None)
        if operacion is None:
            return [f"{metodo} {ruta} no está en el contrato"]
        problemas: list[str] = []
        declarados = {p["name"]: p for p in operacion.get("parameters", []) if p.get("in") == "query"}
        problemas += [f"{metodo} {ruta}: el parámetro «{n}» no está declarado en el contrato" for n in consulta if n not in declarados]
        problemas += [f"{metodo} {ruta}: falta el parámetro requerido «{n}»" for n, p in declarados.items() if p.get("required") and n not in consulta]
        esquema_cuerpo = operacion.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
        if cuerpo is not None and esquema_cuerpo is not None:
            problemas += [f"{metodo} {ruta} (cuerpo): {p}" for p in self._validar(esquema_cuerpo, cuerpo, "$")]
        respuestas = operacion.get("responses", {})
        declarada = respuestas.get(str(estado)) or respuestas.get("default")
        if declarada is None:
            return problemas + [f"{metodo} {ruta}: el estado {estado} no está declarado en el contrato"]
        esquema_respuesta = next((c.get("schema") for t, c in declarada.get("content", {}).items() if "json" in t), None)
        if respuesta is not None and esquema_respuesta is not None:
            problemas += [f"{metodo} {ruta} → {estado}: {p}" for p in self._validar(esquema_respuesta, respuesta, "$")]
        return problemas

    def _validar(self, esquema: dict[str, Any], valor: Any, donde: str) -> list[str]:
        esquema = self._resolver(esquema)
        if valor is None and esquema.get("nullable"):
            return []
        for clave in ("anyOf", "oneOf"):
            if clave in esquema:
                variantes = [self._validar(v, valor, donde) for v in esquema[clave]]
                return [] if any(not v for v in variantes) else [f"{donde}: no cumple ninguna variante ({'; '.join(variantes[0][:1])})"]
        if "allOf" in esquema and len(esquema["allOf"]) == 1:   # la parte única puede ser un enumerado, no un objeto
            return self._validar(esquema["allOf"][0], valor, donde)
        if "allOf" in esquema:
            combinado: dict[str, Any] = {"type": "object", "properties": {}, "required": []}
            for parte in esquema["allOf"]:
                parte = self._resolver(parte)
                combinado["properties"].update(parte.get("properties", {}))
                combinado["required"] += parte.get("required", [])
            return self._validar(combinado, valor, donde)
        tipo = esquema.get("type")
        if tipo in TIPOS and not TIPOS[tipo](valor):
            return [f"{donde}: se esperaba {tipo} y llegó {type(valor).__name__}"]
        if "enum" in esquema and valor not in esquema["enum"]:
            return [f"{donde}: «{valor}» no está entre {esquema['enum']}"]
        problemas: list[str] = []
        if isinstance(valor, dict) and (tipo == "object" or "properties" in esquema):
            propiedades = esquema.get("properties", {})
            problemas += [f"{donde}.{c}: falta el campo requerido" for c in esquema.get("required", []) if c not in valor]
            for campo, v in valor.items():
                if campo in propiedades:
                    problemas += self._validar(propiedades[campo], v, f"{donde}.{campo}")
                elif propiedades and not esquema.get("additionalProperties"):
                    problemas.append(f"{donde}.{campo}: el campo no está en el contrato")
        if isinstance(valor, list) and "items" in esquema:
            for i, elemento in enumerate(valor):
                problemas += self._validar(esquema["items"], elemento, f"{donde}[{i}]")
        return problemas


# --- Para los falsos de las pruebas de contrato (httpx.MockTransport) -------------------------------------------------------------
# El cliente real puede tragarse una excepción (p. ej. degradar la evidencia), así que el falso no lanza: anota las discrepancias en
# `DISCREPANCIAS` y la fixture autouse de cada conftest falla la prueba al terminar si quedó alguna.
DISCREPANCIAS: list[str] = []


def contrato_de(archivo: str) -> "ContratoOpenApi | None":
    """El contrato `docs/contratos/<archivo>` si el harness lo montó (variable CONTRATOS_DIR); si no, None y no se verifica."""
    import os
    carpeta = os.environ.get("CONTRATOS_DIR")
    return ContratoOpenApi(Path(carpeta) / archivo) if carpeta and (Path(carpeta) / archivo).is_file() else None


class FalsoVerificado:
    """Envuelve un falso (`req -> httpx.Response`) y comprueba cada llamada contra el contrato del servicio que imita."""

    def __init__(self, falso: Any, contrato: "ContratoOpenApi | None"):
        self.falso, self.contrato = falso, contrato

    def __getattr__(self, nombre: str) -> Any:   # el estado del falso (sembradas, creadas…) sigue accesible
        return getattr(self.falso, nombre)

    def __call__(self, req: Any) -> Any:
        resp = self.falso(req)
        if self.contrato is not None:
            cuerpo = json.loads(req.content) if req.content else None
            try:
                respuesta = resp.json() if resp.content else None
            except ValueError:
                respuesta = None
            DISCREPANCIAS.extend(self.contrato.verificar(req.method, req.url.path, dict(req.url.params), cuerpo, resp.status_code, respuesta))
        return resp
