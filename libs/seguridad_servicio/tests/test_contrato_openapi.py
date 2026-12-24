"""DT-30: el verificador de falsos contra un OpenAPI. Se prueba con un contrato mínimo y con control negativo por cada tipo de deriva."""
import json

import pytest

from seguridad_servicio.pruebas.contrato_openapi import ContratoOpenApi

CONTRATO = {
    "openapi": "3.1.0",
    "paths": {
        "/v1/lecturas": {"get": {
            "parameters": [
                {"in": "query", "name": "pyme_id", "required": True, "schema": {"type": "integer"}},
                {"in": "query", "name": "limite", "required": False, "schema": {"type": "integer"}},
            ],
            "responses": {
                "200": {"content": {"application/json": {"schema": {"type": "array", "items": {"$ref": "#/components/schemas/Lectura"}}}}},
                "403": {"description": "sin cuerpo declarado"},
            }}},
        "/v1/alertas/": {"post": {
            "requestBody": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Nueva"}}}},
            "responses": {"201": {"content": {"application/json": {"schema": {
                "type": "object", "required": ["id"], "properties": {"id": {"type": "integer"}}}}}}},
        }},
        "/v1/maquinas/{id}/": {"get": {"responses": {"200": {"description": "ok"}}}},
    },
    "components": {"schemas": {
        "Lectura": {"type": "object", "required": ["id", "valores"],
                    "properties": {"id": {"type": "string"}, "valores": {"type": "object"}, "nota": {"anyOf": [{"type": "string"}, {"type": "null"}]}}},
        "Nueva": {"type": "object", "required": ["maquina_id", "puntaje"],
                  "properties": {"maquina_id": {"type": "integer"}, "puntaje": {"type": "number"}}},
    }},
}


@pytest.fixture
def contrato(tmp_path):
    ruta = tmp_path / "c.openapi.json"
    ruta.write_text(json.dumps(CONTRATO))
    return ContratoOpenApi(ruta)


def test_una_llamada_conforme_no_da_discrepancias(contrato):
    assert contrato.verificar("GET", "/v1/lecturas", {"pyme_id": "1"}, None, 200, [{"id": "L-1", "valores": {}, "nota": None}]) == []
    assert contrato.verificar("POST", "/v1/alertas/", {}, {"maquina_id": 3, "puntaje": 0.8}, 201, {"id": 7}) == []
    assert contrato.verificar("GET", "/v1/maquinas/42/", {}, None, 200, None) == []   # ruta con parámetro de ruta
    assert contrato.verificar("GET", "/v1/lecturas", {"pyme_id": "1"}, None, 403, None) == []


@pytest.mark.parametrize("llamada,fragmento", [
    (("GET", "/v1/lecturas/ultimas", {}, None, 200, []), "no está en el contrato"),
    (("DELETE", "/v1/lecturas", {}, None, 200, []), "no está en el contrato"),
    (("GET", "/v1/lecturas", {}, None, 200, []), "pyme_id"),                                             # falta un parámetro requerido
    (("GET", "/v1/lecturas", {"pyme_id": "1", "maquina_id": "2"}, None, 200, []), "maquina_id"),         # parámetro no declarado
    (("POST", "/v1/alertas/", {}, {"maquina_id": 3}, 201, {"id": 1}), "puntaje"),                        # falta un campo requerido del cuerpo
    (("POST", "/v1/alertas/", {}, {"maquina_id": 3, "puntaje": 0.8, "extra": 1}, 201, {"id": 1}), "extra"),
    (("GET", "/v1/lecturas", {"pyme_id": "1"}, None, 418, None), "418"),                                 # estado no declarado
    (("GET", "/v1/lecturas", {"pyme_id": "1"}, None, 200, [{"id": "L-1"}]), "valores"),                  # al falso le falta un campo de la respuesta
    (("GET", "/v1/lecturas", {"pyme_id": "1"}, None, 200, [{"id": 1, "valores": {}}]), "id"),            # tipo equivocado
    (("GET", "/v1/lecturas", {"pyme_id": "1"}, None, 200, [{"id": "L-1", "valores": {}, "sobra": 1}]), "sobra"),
    (("POST", "/v1/alertas/", {}, {"maquina_id": True, "puntaje": 0.8}, 201, {"id": 1}), "maquina_id"),  # bool no es entero
])
def test_cada_tipo_de_deriva_se_detecta(contrato, llamada, fragmento):
    problemas = contrato.verificar(*llamada)
    assert problemas and any(fragmento in p for p in problemas), problemas


def test_un_allof_de_una_sola_parte_conserva_su_tipo(tmp_path):
    """drf-spectacular envuelve así las referencias con `readOnly`, también las de un enumerado (texto, no objeto)."""
    esquema = {"type": "object", "properties": {"estado": {"allOf": [{"$ref": "#/components/schemas/Estado"}], "readOnly": True}}}
    ruta = tmp_path / "c.openapi.json"
    ruta.write_text(json.dumps({
        "paths": {"/v1/x": {"get": {"responses": {"200": {"content": {"application/json": {"schema": esquema}}}}}}},
        "components": {"schemas": {"Estado": {"type": "string", "enum": ["pendiente", "aprobado"]}}},
    }))
    contrato = ContratoOpenApi(ruta)

    assert contrato.verificar("GET", "/v1/x", {}, None, 200, {"estado": "pendiente"}) == []
    assert contrato.verificar("GET", "/v1/x", {}, None, 200, {"estado": "anulado"}) != []
