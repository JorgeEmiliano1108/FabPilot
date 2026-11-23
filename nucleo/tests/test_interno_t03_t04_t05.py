"""F-5 / DT-17 / DT-26: endpoints internos de C-03 para T-03 (historial), T-04 (catálogo) y T-05 (borradores).

SA-02 con su PYME del token y el alcance de cada herramienta (Matriz §6.2/§6.3). Sin acceso cruzado (P-S02).
"""
import time

import pytest
from rest_framework.test import APIClient
from datetime import timedelta

from django.utils import timezone

from nucleo_comun.roles import Rol

from tests.claves import token as firmar

BASE = "/api/interno/v1/"


@pytest.fixture
def cliente_api():
    return APIClient()


def tk(scope, pyme_id=1, cuenta="SA-02"):
    return firmar(cuenta, scope=scope, pyme=pyme_id, exp=int(time.time()) + 300)


def llamar(cliente, metodo, ruta, scope, pyme_id=1, cuerpo=None, params=None, cuenta="SA-02", traza=None):
    c = cliente
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk(scope, pyme_id, cuenta)}")
    cab = {"HTTP_X_REQUEST_ID": traza} if traza else {}
    return (c.get(ruta, params or {}, format="json", **cab) if metodo == "get"
            else c.post(ruta, cuerpo or {}, format="json", **cab))


def test_t03_historial_solo_de_la_maquina_y_pyme_del_token(crear_usuario, cliente_api, pyme_a, pyme_b, maquina_a, maquina_b):
    from aplicaciones.paros.models import Paro
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for maq, horas in ((maquina_a, 5), (maquina_a, 1), (maquina_b, 2)):
        inicio = timezone.now() - timedelta(hours=horas)
        Paro.objects.sin_filtro_de_pyme().create(
            pyme=pyme_a if maq == maquina_a else pyme_b, maquina=maq, inicio=inicio,
            fin=inicio + timedelta(hours=1), tipo="no_planificado", causa="Ruido",
            captured_at=inicio, registrado_por=u,
        )
    r = llamar(cliente_api, "get", BASE + "paros/", "paros:leer", pyme_a.pk,
               params={"maquina_id": maquina_a.pk, "desde": (timezone.now() - timedelta(hours=3)).isoformat()})
    assert r.status_code == 200
    assert [p["causa"] for p in r.json()] == ["Ruido"]


def test_t03_sin_alcance_o_otra_cuenta_es_403(cliente_api, pyme_a):
    assert llamar(cliente_api, "get", BASE + "paros/", "repuestos:buscar", pyme_a.pk).status_code == 403
    assert llamar(cliente_api, "get", BASE + "paros/", "paros:leer", pyme_a.pk, cuenta="SA-03").status_code == 403


def test_t04_busca_en_el_catalogo_de_la_pyme_del_token(cliente_api, pyme_a, pyme_b):
    from aplicaciones.alertas.models import Repuesto
    Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="R-1", nombre="Rodamiento 6205", precio=1250,
        creado_por_tipo="persona", creado_por="1",
    )
    Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_b, codigo="R-2", nombre="Filtro de aceite", precio=180,
        creado_por_tipo="persona", creado_por="2",
    )
    r = llamar(cliente_api, "get", BASE + "repuestos/", "repuestos:buscar", pyme_a.pk,
               params={"texto": "Desgaste del rodamiento del husillo"})
    assert r.status_code == 200
    assert [x["nombre"] for x in r.json()] == ["Rodamiento 6205"]


def test_t05_crea_borrador_pendiente_y_no_puede_aprobar(cliente_api, crear_usuario, pyme_a, maquina_a):
    from aplicaciones.alertas.models import Alerta, Repuesto
    from aplicaciones.ordenes.models import Borrador
    u = crear_usuario(Rol.TECNICO, pyme_a)
    repuesto = Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="R-1", nombre="Rodamiento", precio=1250, creado_por_tipo="persona", creado_por=str(u.pk))
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, maquina=maquina_a, codigo="A-1", puntaje=0.85, umbral=maquina_a.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por=str(u.pk))
    r = llamar(cliente_api, "post", BASE + "borradores/", "borradores:crear", pyme_a.pk,
               cuerpo={"alerta_id": alerta.pk, "repuesto_id": repuesto.pk, "cantidad": 2})
    assert r.status_code == 201, r.content
    b = Borrador.objects.sin_filtro_de_pyme().get()
    assert b.estado == "pendiente" and b.creado_por_tipo == "cuenta_de_servicio"
    assert r.json()["id"] == f"B-{b.pk}"


def test_t05_un_borrador_por_alerta_y_limite_de_monto(cliente_api, pyme_a, maquina_a, crear_usuario):
    from aplicaciones.alertas.models import Alerta, Repuesto
    from aplicaciones.ordenes.models import Borrador
    u = crear_usuario(Rol.TECNICO, pyme_a)
    repuesto = Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="R-1", nombre="Rodamiento", precio=1250, creado_por_tipo="persona", creado_por=str(u.pk))
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, maquina=maquina_a, codigo="A-1", puntaje=0.85, umbral=maquina_a.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por=str(u.pk))
    cuerpo = {"alerta_id": alerta.pk, "repuesto_id": repuesto.pk, "cantidad": 2}
    assert llamar(cliente_api, "post", BASE + "borradores/", "borradores:crear", pyme_a.pk, cuerpo=cuerpo).status_code == 201
    assert llamar(cliente_api, "post", BASE + "borradores/", "borradores:crear", pyme_a.pk, cuerpo=cuerpo).status_code == 409
    assert Borrador.objects.sin_filtro_de_pyme().count() == 1


def test_t05_sobre_el_limite_aviso_al_administrador_y_bitacora_sin_borrador(cliente_api, crear_usuario, pyme_a, maquina_a):
    """RF-08 / PRD S6: monto sobre el Límite de monto → 422, aviso a R-01 y entrada de Bitácora, sin Borrador."""
    from aplicaciones.alertas.models import Alerta, Repuesto
    from aplicaciones.bitacora.models import Entrada
    from aplicaciones.notificaciones.models import Notificacion
    from aplicaciones.ordenes.models import Borrador

    crear_usuario(Rol.ADMIN, pyme_a)
    repuesto = Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="R-2", nombre="Rodamiento caro", precio=25000,
        creado_por_tipo="persona", creado_por="SA-02")
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, maquina=maquina_a, codigo="A-2", puntaje=0.9, umbral=maquina_a.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por="SA-02")

    r = llamar(cliente_api, "post", BASE + "borradores/", "borradores:crear", pyme_a.pk,
               cuerpo={"alerta_id": alerta.pk, "repuesto_id": repuesto.pk, "cantidad": 1, "traza_id": "traza-limite"})

    assert r.status_code == 422
    assert not Borrador.objects.sin_filtro_de_pyme().exists()
    avisos = Notificacion.objects.de(pyme_a)
    assert [a.titulo for a in avisos] == ["Borrador omitido por limite de monto"]
    assert avisos[0].alerta_id == alerta.pk and avisos[0].borrador_id is None
    assert avisos[0].usuario.rol == Rol.ADMIN
    entrada = Entrada.objects.de(pyme_a).get()
    assert entrada.accion == "omitir borrador por limite de monto"
    assert entrada.traza_id == "traza-limite" and entrada.cuenta_servicio == "SA-02"


def test_cada_herramienta_de_agente_escribe_una_entrada_con_su_traza(cliente_api, crear_usuario, pyme_a, maquina_a, crear_borrador):
    """DT-49 / RF-11 / P-S08: T-03, T-04 y T-05 dejan entrada de agente con la traza de la petición, en la misma transacción."""
    from aplicaciones.alertas.models import Alerta, Repuesto
    from aplicaciones.bitacora.models import Entrada
    u = crear_usuario(Rol.TECNICO, pyme_a)
    repuesto = Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="R-1", nombre="Rodamiento", precio=1250, creado_por_tipo="persona", creado_por=str(u.pk))
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, maquina=maquina_a, codigo="A-1", puntaje=0.85, umbral=maquina_a.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por=str(u.pk))
    traza = "traza-de-la-peticion"
    assert llamar(cliente_api, "get", BASE + "paros/", "paros:leer", pyme_a.pk, traza=traza,
                  params={"maquina_id": maquina_a.pk, "desde": (timezone.now() - timedelta(days=1)).isoformat()}).status_code == 200
    assert llamar(cliente_api, "get", BASE + "repuestos/", "repuestos:buscar", pyme_a.pk, traza=traza,
                  params={"texto": "rodamiento"}).status_code == 200
    assert llamar(cliente_api, "post", BASE + "borradores/", "borradores:crear", pyme_a.pk, traza=traza,
                  cuerpo={"alerta_id": alerta.pk, "repuesto_id": repuesto.pk, "cantidad": 1}).status_code == 201
    entradas = Entrada.objects.de(pyme_a).order_by("id")
    assert [e.accion for e in entradas] == [
        "leer historial de paros", "buscar repuestos", "crear borrador por agente"
    ]
    assert all(e.actor_tipo == "agente" and e.cuenta_servicio == "SA-02" and e.traza_id == "traza-de-la-peticion" for e in entradas)


def test_si_la_bitacora_falla_el_borrador_no_se_crea(cliente_api, crear_usuario, pyme_a, maquina_a, monkeypatch):
    """DT-49 / DT-37: la entrada y el borrador se escriben en la misma transacción."""
    from aplicaciones.alertas.models import Alerta, Repuesto
    from aplicaciones.ordenes.models import Borrador
    u = crear_usuario(Rol.TECNICO, pyme_a)
    repuesto = Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="R-1", nombre="Rodamiento", precio=1250, creado_por_tipo="persona", creado_por=str(u.pk))
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, maquina=maquina_a, codigo="A-1", puntaje=0.85, umbral=maquina_a.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por=str(u.pk))

    def fallar(**kwargs):
        raise RuntimeError("fallo inyectado en la bitácora")

    monkeypatch.setattr("aplicaciones.ordenes.casos_de_uso.registrar_evento", fallar)
    r = llamar(cliente_api, "post", BASE + "borradores/", "borradores:crear", pyme_a.pk,
               cuerpo={"alerta_id": alerta.pk, "repuesto_id": repuesto.pk, "cantidad": 1})
    assert r.status_code >= 500
    assert not Borrador.objects.sin_filtro_de_pyme().exists()
