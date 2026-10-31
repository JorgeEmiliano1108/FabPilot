"""RNF-06 / LLM02 (P-A04): nombres y correos enmascarados antes de la traza."""
from ms_agentes.dominio.privacidad import enmascarar, enmascarar_texto


def test_enmascara_correos_y_telefonos():
    t = enmascarar_texto("Avisar a laura.rios@metalbajio.mx o al 477 123 4567")
    assert "laura.rios" not in t and "4567" not in t and "[correo]" in t and "[teléfono]" in t


def test_enmascara_nombres_conocidos_sin_distinguir_mayusculas():
    assert enmascarar_texto("Registrado por Marco Díaz; llamó marco díaz", frozenset({"Marco Díaz"})) == "Registrado por [persona]; llamó [persona]"


def test_enmascara_dentro_de_estructuras_y_conserva_ids_y_numeros():
    sal = enmascarar({"evidencia": ["L-20481", "P-318"], "causa": "contactar a iván soto", "pasos": 7}, frozenset({"Iván Soto"}))
    assert sal == {"evidencia": ["L-20481", "P-318"], "causa": "contactar a [persona]", "pasos": 7}


def test_no_confunde_un_id_hexadecimal_con_un_telefono():
    """Regresión: «3f87a5fb0123456789e4…» perdía su ID de traza (RF-11) porque 10 dígitos parecían un teléfono."""
    traza = {"traza_id": "3f87a5fb0123456789e483635afb6f10", "evidencia": ["L-2048112345", "P-318"], "pasos": 7}
    assert enmascarar(traza) == traza
    assert enmascarar_texto("llamar al 477-123-4567 o al +52 477 123 4567") == "llamar al [teléfono] o al [teléfono]"
