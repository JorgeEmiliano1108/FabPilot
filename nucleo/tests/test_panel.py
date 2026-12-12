"""ADR 0033: panel de máquinas por PYME con nivel de riesgo derivado de la última Alerta."""
from decimal import Decimal

from aplicaciones.alertas.models import Alerta
from nucleo_comun.roles import Rol


def test_el_panel_muestra_solo_las_maquinas_de_la_pyme(crear_usuario, cliente_de, pyme_a, maquina_a, maquina_b):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.get("/api/v1/maquinas/panel/")
    assert r.status_code == 200
    assert [m["id"] for m in r.json()["maquinas"]] == [maquina_a.pk]


def test_sin_alerta_el_nivel_es_sin_dato_no_bajo(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    fila = cliente.get("/api/v1/maquinas/panel/").json()["maquinas"][0]
    assert fila["nivel_de_riesgo"] == "sin_dato"
    assert fila["puntaje"] is None


def test_sin_alerta_la_maquina_esta_en_modo_basico(crear_usuario, cliente_de, pyme_a, maquina_a):
    """ADR 0062: sin evaluación la Máquina no está «rota»; se mantiene por fecha de compra."""
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert cliente.get("/api/v1/maquinas/panel/").json()["maquinas"][0]["modo"] == "basico"


def test_con_alerta_la_maquina_esta_en_modo_predictivo(crear_usuario, cliente_de, pyme_a, maquina_a):
    Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.10"), umbral=Decimal("0.70"))
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert cliente.get("/api/v1/maquinas/panel/").json()["maquinas"][0]["modo"] == "predictivo"


def test_el_nivel_de_riesgo_viene_de_la_ultima_alerta(crear_usuario, cliente_de, pyme_a, maquina_a):
    Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.85"), umbral=Decimal("0.70"))
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    fila = cliente.get("/api/v1/maquinas/panel/").json()["maquinas"][0]
    assert fila["nivel_de_riesgo"] == "alto"
    # DESIGN §5: la tarjeta de máquina muestra el puntaje contra el umbral, no solo el nivel.
    assert fila["puntaje"] == "0.85"
    assert fila["ultima_lectura"] is None  # declarado no verificable en la Matriz §9.3
