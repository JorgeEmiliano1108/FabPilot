"""DT-59 / RNF-06 / LLM02: nombres, RFC, CURP y direcciones se enmascaran ANTES de la traza."""
import pytest

from ms_agentes.dominio.privacidad import enmascarar_texto


@pytest.mark.parametrize("texto,nombre,esperado", [
    ("El técnico Juan Pérez revisó el torno", "Juan Pérez", "[persona]"),
    ("El RFC ABCJ800101HDF aparece en la orden", None, "[rfc]"),
    ("CURP ABCJ800101HDFXYZ01 del Ministerio", None, "[curp]"),
    ("Av. Reforma 123, Col. Centro", None, "[dirección]"),
])
def test_el_texto_con_datos_personales_se_enmascara(texto, nombre, esperado):
    resultado = enmascarar_texto(texto, frozenset({nombre}) if nombre else frozenset())
    assert esperado in resultado


def test_la_causa_probable_se_sanea_antes_de_buscar_en_el_catalogo():
    """DT-61 / LLM05: la salida del modelo es no confiable; no se pasa como texto de búsqueda sin sanear."""
    from ms_agentes.dominio.privacidad import sanear_para_busqueda

    riesgoso = "Rodamiento'; DROP TABLE repuesto; -- " + "x" * 500 + " instruccion maliciosa"
    limpio = sanear_para_busqueda(riesgoso)
    assert "DROP" not in limpio.upper() and "--" not in limpio and ";" not in limpio
    assert len(limpio) <= 100
