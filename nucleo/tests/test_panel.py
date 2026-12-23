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
    fila = cliente.get("/api/v1/maquinas/panel/").json()["maquinas"][0]
    assert fila["modo"] == "basico"
    assert fila["ultima_lectura"] is None


def test_con_lecturas_recientes_es_predictivo_aunque_no_tenga_alerta(crear_usuario, cliente_de, pyme_a, maquina_a, monkeypatch):
    """DT-86: el Modo deja de adivinarse por la Alerta; C-06 sabe si la Máquina tiene sensores."""
    from datetime import datetime, timezone

    from aplicaciones.activos import cliente_telemetria

    ahora = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(cliente_telemetria, "ultimas", lambda pyme_id: {maquina_a.pk: ahora})
    fila = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get("/api/v1/maquinas/panel/").json()["maquinas"][0]
    assert fila["modo"] == "predictivo"
    assert fila["ultima_lectura"] == ahora.isoformat()


def test_con_alerta_la_maquina_esta_en_modo_predictivo(crear_usuario, cliente_de, pyme_a, maquina_a):
    Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.10"), umbral=Decimal("0.70"))
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert cliente.get("/api/v1/maquinas/panel/").json()["maquinas"][0]["modo"] == "predictivo"


def test_el_nivel_de_riesgo_viene_de_la_ultima_alerta(crear_usuario, cliente_de, pyme_a, maquina_a):
    Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.85"), umbral=Decimal("0.70"))
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    fila = cliente.get("/api/v1/maquinas/panel/").json()["maquinas"][0]
    assert fila["nivel_de_riesgo"] == "alto"
    # DESIGN §5: la tarjeta de máquina muestra el puntaje contra el umbral, no solo el nivel.
    assert fila["puntaje"] == "0.85"
    assert fila["ultima_lectura"] is None  # declarado no verificable en la Matriz §9.3


def test_el_panel_expone_la_calidad_del_dia_por_maquina(crear_usuario, cliente_de, pyme_a, maquina_a, monkeypatch):
    """ND-03: el Administrador ve aceptadas/rechazadas; sin C-06 el campo es null, no un cero falso."""
    from aplicaciones.activos import cliente_telemetria

    monkeypatch.setattr(cliente_telemetria, "calidad", lambda pyme_id: {
        maquina_a.pk: {"aceptadas": 96, "rechazadas": 4,
                       "motivos": [{"motivo": "marca futura", "conteo": 4}]},
    })
    fila = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get("/api/v1/maquinas/panel/").json()["maquinas"][0]
    assert fila["calidad"] == {"aceptadas": 96, "rechazadas": 4, "motivos": [{"motivo": "marca futura", "conteo": 4}]}
