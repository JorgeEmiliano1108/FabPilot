"""C-0 / DT-30: el contrato publicado declara las rutas y campos internos que C-04 consume (T-03/T-04/T-05 y alertas).

Si una ruta o un campo desaparece del OpenAPI, esta prueba falla aunque las pruebas de unidad sigan verdes: es la
red de seguridad contra la deriva silenciosa del falso de C-04, que se mantiene a mano.
"""
from pathlib import Path

import yaml

CONTRATO = Path("/contratos/nucleo.openapi.yaml")   # montado por pruebas/ejecutar_nucleo.sh

RUTAS = {
    "/api/interno/v1/alertas/": "post",
    "/api/interno/v1/paros/": "get",
    "/api/interno/v1/repuestos/": "get",
    "/api/interno/v1/borradores/": "post",
    "/api/interno/v1/perfil/": "get",
}

CAMPOS = {
    "CrearAlertaSerializador": {"maquina_id", "puntaje"},
    "CrearBorradorSerializador": {"alerta_id", "repuesto_id", "cantidad"},
}


def test_el_contrato_publicado_declara_las_rutas_que_consumen_los_agentes():
    spec = yaml.safe_load(CONTRATO.read_text())
    paths = spec["paths"]
    for ruta, metodo in RUTAS.items():
        assert ruta in paths, f"falta {ruta} en el contrato"
        assert metodo in paths[ruta], f"falta {metodo} {ruta}"


def test_el_contrato_declara_los_campos_de_las_peticiones():
    spec = yaml.safe_load(CONTRATO.read_text())
    esquemas = spec["components"]["schemas"]
    for nombre, esperados in CAMPOS.items():
        assert nombre in esquemas, f"falta el esquema {nombre}"
        props = set(esquemas[nombre].get("properties", {}))
        assert esperados <= props, f"{nombre}: faltan {esperados - props}"


def test_el_contrato_no_declara_la_pyme_en_el_cuerpo_de_las_peticiones():
    """La PYME la fija el token (RF-02): si aparece en el cuerpo, un agente podría elegirla."""
    spec = yaml.safe_load(CONTRATO.read_text())
    esquemas = spec["components"]["schemas"]
    for nombre in CAMPOS:
        props = set(esquemas[nombre].get("properties", {}))
        assert not ({"pyme", "pyme_id"} & props), f"{nombre} expone la PYME en el cuerpo"
