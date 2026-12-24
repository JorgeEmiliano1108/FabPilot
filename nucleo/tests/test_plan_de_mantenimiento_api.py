"""S4 · API del Plan y notificaciones de mantenimiento, con PYME y rol aislados."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone
from nucleo_comun.roles import Rol

from aplicaciones.alertas.models import Alerta
from aplicaciones.componentes.models import FichaDeModelo
from aplicaciones.cuentas.models import Usuario
from aplicaciones.mantenimiento.plan import sumar_meses
from aplicaciones.notificaciones.models import Notificacion

URL = "/api/v1/maquinas/{}/plan-de-mantenimiento/"


@pytest.fixture
def contexto(pyme_a, maquina_a):
    maquina_a.marca, maquina_a.modelo = "Haas", "VF-2"
    maquina_a.fecha_compra = timezone.localdate() - timedelta(days=170)
    maquina_a.save()
    FichaDeModelo.objects.create(
        pyme=pyme_a, marca="Haas", modelo="VF-2", aprobado=True,
        mantenimiento=[{"tarea": "Cambiar aceite", "cada_cuanto": "6 meses", "meses": 6,
                        "pagina": 14, "documento_id": 11, "fuente": "Manual VF-2"}],
    )
    return maquina_a


def test_el_tecnico_ve_el_plan_con_fuente(cliente_de, crear_usuario, pyme_a, contexto):
    for correo in ("uno@prueba.mx", "dos@prueba.mx"):
        cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email=correo))
        r = cliente.get(URL.format(contexto.pk))
        assert r.status_code == 200, r.content
        datos = r.json()
        assert datos["estado_general"] in ("al_dia", "proximo", "vencido")
        tarea = datos["tareas"][0]
        assert tarea["tarea"] == "Cambiar aceite" and tarea["pagina"] == 14
        assert tarea["fecha_sugerida"] and tarea["fuente"] == "Manual VF-2"


def test_r05_y_otra_pyme_no_ven_el_plan(cliente_de, crear_usuario, pyme_a, pyme_b, contexto):
    administrador_usuario = Usuario.objects.create_user(
        email="administrador@prueba.mx", password="contrasena-solo-para-pruebas-1",
        nombre="Administrador", rol="R-05", pyme=None,
    )
    administrador = cliente_de(administrador_usuario)
    assert administrador.get(URL.format(contexto.pk)).status_code == 403
    otra = cliente_de(crear_usuario("R-04", pyme_b, email="otra@prueba.mx"))
    assert otra.get(URL.format(contexto.pk)).status_code == 404


def test_sin_ficha_aprobada_usa_el_intervalo_por_defecto(cliente_de, crear_usuario, pyme_a, maquina_a):
    """ADR 0062: una PYME sin Manual aprobado y sin sensores ve un Plan real, no un plan vacío."""
    maquina_a.fecha_compra = timezone.localdate() - timedelta(days=100)
    maquina_a.save(update_fields=["fecha_compra"])
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    datos = cliente.get(URL.format(maquina_a.pk)).json()

    assert datos["conocimiento_aprobado"] is False and datos["modo"] == "basico"
    tarea, = datos["tareas"]
    assert tarea["origen"] == "intervalo_por_defecto" and tarea["tarea"] == "Revisión general"
    assert tarea["fecha_sugerida"] == (maquina_a.fecha_compra + timedelta(days=180)).isoformat()
    assert datos["estado_general"] == "al_dia"


def test_con_lecturas_el_plan_es_predictivo_aunque_no_haya_alerta(cliente_de, crear_usuario, pyme_a, maquina_a, monkeypatch):
    """DT-86: el Plan y el panel usan la misma fuente del Modo."""
    from datetime import datetime, timezone

    from aplicaciones.activos import cliente_telemetria

    monkeypatch.setattr(cliente_telemetria, "ultimas",
                        lambda pyme_id: {maquina_a.pk: datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)})
    datos = cliente_de(crear_usuario("R-04", pyme_a)).get(URL.format(maquina_a.pk)).json()
    assert datos["modo"] == "predictivo"


def test_sin_fecha_de_compra_el_plan_dice_que_falta(cliente_de, crear_usuario, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    datos = cliente.get(URL.format(maquina_a.pk)).json()
    tarea, = datos["tareas"]
    assert datos["estado_general"] == "sin_fecha_de_compra" and tarea["fecha_sugerida"] is None


def test_no_se_usa_la_ficha_de_otro_modelo(cliente_de, crear_usuario, pyme_a, contexto):
    FichaDeModelo.objects.de(pyme_a).filter(marca="Haas").update(modelo="VF-3")
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    datos = cliente.get(URL.format(contexto.pk)).json()
    assert datos["conocimiento_aprobado"] is False
    assert datos["tareas"][0]["origen"] == "intervalo_por_defecto"


def test_sin_fecha_de_compra_no_se_calcula(cliente_de, crear_usuario, pyme_a, contexto):
    contexto.fecha_compra = None
    contexto.save()
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    tareas = cliente.get(URL.format(contexto.pk)).json()["tareas"]
    assert all(t["fecha_sugerida"] is None and t["estado"] == "sin_fecha_de_compra" for t in tareas)


def test_el_riesgo_alto_adelanta_la_fecha_en_la_api(cliente_de, crear_usuario, pyme_a, contexto):
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    antes = cliente.get(URL.format(contexto.pk)).json()["tareas"][0]["fecha_sugerida"]
    Alerta.objects.create(pyme=pyme_a, maquina=contexto, puntaje=Decimal("0.95"), umbral=Decimal("0.70"))
    despues = cliente.get(URL.format(contexto.pk)).json()["tareas"][0]["fecha_sugerida"]
    assert date.fromisoformat(despues) < date.fromisoformat(antes)


def test_la_notificacion_de_proximo_se_crea_una_sola_vez(pyme_a, contexto):
    base = contexto.fecha_compra
    FichaDeModelo.objects.de(pyme_a).update(
        mantenimiento=[{"tarea": "Cambiar aceite", "cada_cuanto": "6 meses", "meses": 6,
                        "pagina": 14, "fuente": "Manual VF-2"}])
    # La fecha sugerida queda a 5 días: el aviso de «próximo» debe aparecer.
    contexto.fecha_compra = timezone.localdate() - (sumar_meses(base, 6) - base - timedelta(days=5))
    contexto.save()
    call_command("generar_notificaciones_mantenimiento")
    call_command("generar_notificaciones_mantenimiento")
    assert Notificacion.objects.de(pyme_a).filter(tipo=Notificacion.Tipo.MANTENIMIENTO).count() == 1


def test_contexto_de_notificacion_se_serializa(cliente_de, crear_usuario, pyme_a, contexto):
    Notificacion.objects.create(pyme=pyme_a, tipo=Notificacion.Tipo.MANTENIMIENTO,
                                titulo="Mantenimiento sugerido", cuerpo="Cambiar aceite",
                                referencia_id=f"mantenimiento:{contexto.pk}:14:Cambiar aceite")
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    datos = cliente.get("/api/v1/notificaciones/").json()["results"][0]
    assert datos["contexto"] == {"tipo": "mantenimiento", "maquina_id": contexto.pk, "pagina": 14}
    assert "referencia_id" not in datos
