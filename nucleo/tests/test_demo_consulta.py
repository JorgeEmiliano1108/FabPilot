"""Demo con datos falsos: endpoints de consulta (P2 a P6) y semilla idempotente.

Cubre el aislamiento por PYME (P-S02) de los recursos nuevos, la forma de las respuestas que consumen las pantallas
y el cálculo del tablero. La semilla se ejecuta dos veces: los conteos no cambian.
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia, Repuesto
from aplicaciones.ordenes.models import Borrador
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol


def crear_paro(pyme, maquina, usuario, *, inicio=None, horas=2, tipo=Paro.Tipo.NO_PLANIFICADO, causa="Falla"):
    inicio = inicio or timezone.now() - timedelta(hours=horas)
    return Paro.objects.create(
        pyme=pyme, maquina=maquina, inicio=inicio, fin=inicio + timedelta(hours=horas),
        tipo=tipo, causa=causa, captured_at=inicio, registrado_por=usuario,
    )


def crear_alerta(pyme, maquina, usuario, **extra):
    datos = dict(
        pyme=pyme, maquina=maquina, puntaje=Decimal("0.82"), umbral=maquina.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, cantidad_sugerida=2,
        creado_por_tipo="persona", creado_por=str(usuario.pk),
    ) | extra
    return Alerta.objects.create(**datos)


def test_sembrar_demo_es_idempotente(db):
    def conteos():
        return (
            Pyme.objects.count(), Maquina.objects.sin_filtro_de_pyme().count(), Paro.objects.sin_filtro_de_pyme().count(),
            Repuesto.objects.sin_filtro_de_pyme().count(), Alerta.objects.sin_filtro_de_pyme().count(),
            Diagnostico.objects.sin_filtro_de_pyme().count(), Evidencia.objects.sin_filtro_de_pyme().count(),
            Borrador.objects.sin_filtro_de_pyme().count(),
        )

    call_command("sembrar_demo", verbosity=0)
    primera = conteos()
    call_command("sembrar_demo", verbosity=0)
    assert conteos() == primera
    assert primera[0] == 1 and primera[1] == 3 and primera[2] >= 4 and primera[4] >= 3 and primera[7] >= 3


def test_get_paros_solo_devuelve_los_de_mi_pyme_y_calcula_la_duracion(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a, maquina_b):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    crear_paro(pyme_a, maquina_a, u, horas=2)
    crear_paro(pyme_b, maquina_b, crear_usuario(Rol.ADMIN, pyme_b, email="admin-b@prueba.mx"), horas=5)
    r = cliente_de(u).get("/api/v1/paros/")
    assert r.status_code == 200
    assert len(r.json()["results"]) == 1
    paro = r.json()["results"][0]
    assert paro["maquina_nombre"] == "Torno CNC 03"
    assert paro["abierto"] is False
    assert paro["duracion_horas"] == pytest.approx(2.0)


def test_get_paro_de_otra_pyme_es_404(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_b):
    ajeno = crear_paro(pyme_b, maquina_b, crear_usuario(Rol.ADMIN, pyme_b, email="admin-b@prueba.mx"))
    assert cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).get(f"/api/v1/paros/{ajeno.pk}/").status_code == 404


def test_get_alerta_trae_diagnostico_evidencia_repuesto_y_borrador(crear_usuario, cliente_de, pyme_a, maquina_a, crear_borrador):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    repuesto = Repuesto.objects.create(pyme=pyme_a, codigo="R-6205", nombre="Rodamiento 6205-2RS", precio=Decimal("1250.00"),
                                       creado_por_tipo="persona", creado_por=str(u.pk))
    alerta = crear_alerta(pyme_a, maquina_a, u, repuesto_sugerido=repuesto)
    Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, causa_probable="Desgaste del rodamiento del husillo", estado="completa",
                               creado_por_tipo="persona", creado_por=str(u.pk))
    Evidencia.objects.create(pyme=pyme_a, alerta=alerta, tipo="lectura", referencia="L-20481", detalle="Vibración 4.2 mm/s",
                             creado_por_tipo="persona", creado_por=str(u.pk))
    b = crear_borrador(pyme_a, maquina_a, alerta=alerta, repuesto=repuesto)
    r = cliente_de(u).get(f"/api/v1/alertas/{alerta.pk}/")
    assert r.status_code == 200
    d = r.json()
    assert d["maquina_nombre"] == "Torno CNC 03"
    assert d["diagnostico"]["causa_probable"] == "Desgaste del rodamiento del husillo"
    assert d["evidencias"][0]["referencia"] == "L-20481"
    assert d["repuesto"]["nombre"] == "Rodamiento 6205-2RS"
    assert d["borrador_id"] == b.pk
    assert d["dentro_del_limite"] is True


def test_get_alertas_lista_y_aislamiento(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a, maquina_b):
    u_a, u_b = crear_usuario(Rol.ADMIN, pyme_a), crear_usuario(Rol.ADMIN, pyme_b, email="admin-b@prueba.mx")
    propia, ajena = crear_alerta(pyme_a, maquina_a, u_a), crear_alerta(pyme_b, maquina_b, u_b)
    cliente = cliente_de(u_a)
    assert [a["id"] for a in cliente.get("/api/v1/alertas/").json()["results"]] == [propia.pk]
    assert cliente.get(f"/api/v1/alertas/{ajena.pk}/").status_code == 404


def test_get_borradores_lista_y_aislamiento(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a, maquina_b, crear_borrador):
    u_a = crear_usuario(Rol.ADMIN, pyme_a)
    propio = crear_borrador(pyme_a, maquina_a)
    ajeno = crear_borrador(pyme_b, maquina_b)
    cliente = cliente_de(u_a)
    r = cliente.get("/api/v1/borradores/")
    assert r.status_code == 200
    assert [b["id"] for b in r.json()["results"]] == [propio.pk]
    assert r.json()["results"][0]["maquina_nombre"] == "Torno CNC 03"
    assert cliente.get(f"/api/v1/borradores/{ajeno.pk}/").status_code == 404


def test_maquina_trae_puntaje_y_alerta_activa(crear_usuario, cliente_de, pyme_a, maquina_a):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    maquina_a.puntaje_riesgo = Decimal("0.82")
    maquina_a.save(update_fields=["puntaje_riesgo"])
    alerta = crear_alerta(pyme_a, maquina_a, u)
    d = cliente_de(u).get(f"/api/v1/maquinas/{maquina_a.pk}/").json()
    assert d["puntaje_riesgo"] == "0.82"
    assert d["alerta_activa"] == alerta.pk


def test_tablero_calcula_horas_no_planificadas_y_filtra_por_maquina(crear_usuario, cliente_de, pyme_a, maquina_a, maquina_b):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    crear_paro(pyme_a, maquina_a, u, horas=2)
    crear_paro(pyme_a, maquina_a, u, horas=1)
    crear_paro(pyme_a, maquina_a, u, horas=5, tipo=Paro.Tipo.PLANIFICADO)
    crear_paro(pyme_a, maquina_b, u, horas=4)
    cliente = cliente_de(u)
    todas = cliente.get("/api/v1/tablero/").json()
    solo_a = cliente.get(f"/api/v1/tablero/?maquina={maquina_a.pk}").json()
    assert todas["horas_paro_no_planificado"] == pytest.approx(7.0)
    assert solo_a["horas_paro_no_planificado"] == pytest.approx(3.0)
    assert todas["sin_datos"] is False


def test_tablero_sin_datos_no_inventa_ceros(crear_usuario, cliente_de, pyme_a):
    d = cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).get("/api/v1/tablero/")
    assert d.status_code == 200
    assert d.json()["sin_datos"] is True
    assert d.json()["horas_paro_no_planificado"] is None


def test_el_tablero_es_solo_del_administrador(crear_usuario, cliente_de, pyme_a):
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get("/api/v1/tablero/").status_code == 403


def test_las_cuentas_de_la_demo_entran_y_ven_lo_suyo(db):
    """El guion de la demo empieza en P1: las credenciales sembradas tienen que servir contra el servidor real."""
    from rest_framework.test import APIClient

    call_command("sembrar_demo", verbosity=0)

    def entrar(correo):
        c = APIClient()
        r = c.post("/api/v1/auth/token/", {"email": correo, "password": "DemoFabPilot2026!"}, format="json")
        assert r.status_code == 200, r.content
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
        return c

    administrador, tecnico = entrar("laura.rios@demo.mx"), entrar("marco.diaz@demo.mx")
    assert len(administrador.get("/api/v1/maquinas/").json()["results"]) == 3
    assert administrador.get("/api/v1/tablero/").status_code == 200
    assert tecnico.get("/api/v1/alertas/").status_code == 200
    assert tecnico.get("/api/v1/tablero/").status_code == 403      # P6 es solo del Administrador
