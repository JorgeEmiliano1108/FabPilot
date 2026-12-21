"""Ola 5 / ADR 0048 enmendada: el Diagnóstico En proceso es una fila durable con lease e intentos."""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.alertas.models import Alerta, Diagnostico, EstadoDiagnostico
from tests.claves import ClienteDeServicio, token as firmar


def cliente_de(pyme_id, plataforma=True):
    """El worker de plataforma firma con pyme=0 y el claim explícito de alcance (DT-104)."""
    extra = {"alcance": "plataforma"} if pyme_id == 0 and plataforma else {}
    return ClienteDeServicio('SA-02', scope='diagnosticos:crear', pyme=pyme_id, **extra)


def crear_diagnostico(pyme, maquina):
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme, maquina=maquina, puntaje=Decimal("0.82"), umbral=Decimal("0.70"))
    return Diagnostico.objects.create(
        pyme=pyme, alerta=alerta, estado=EstadoDiagnostico.EN_PROCESO, etapa="leyendo_datos")


def test_reclamar_devuelve_la_fila_y_la_bloquea(pyme_a, maquina_a):
    diagnostico = crear_diagnostico(pyme_a, maquina_a)
    cliente = cliente_de(pyme_a.pk)
    r = cliente.post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    assert r.status_code == 200, r.content
    datos = r.json()
    assert {k: v for k, v in datos.items() if k != "lease"} == {
        "pendiente": True, "diagnostico_id": diagnostico.pk, "alerta_id": diagnostico.alerta_id,
        "maquina_id": maquina_a.pk, "pyme_id": pyme_a.pk, "traza_id": "", "intento": 1,
    }
    diagnostico.refresh_from_db()
    assert diagnostico.intentos == 1 and diagnostico.bloqueado_hasta > timezone.now()
    assert datos["lease"] and diagnostico.lease == datos["lease"]

    # Un segundo worker no puede llevarse la misma fila mientras el lease está vivo.
    assert cliente.post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json").json() == {"pendiente": False}


def test_otra_pyme_no_puede_reclamar_la_fila(pyme_a, pyme_b, maquina_a):
    crear_diagnostico(pyme_a, maquina_a)
    r = cliente_de(pyme_b.pk).post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    assert r.status_code == 200 and r.json() == {"pendiente": False}


def test_un_lease_vencido_se_reclama_otra_vez(pyme_a, maquina_a):
    diagnostico = crear_diagnostico(pyme_a, maquina_a)
    cliente = cliente_de(pyme_a.pk)
    cliente.post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    Diagnostico.objects.sin_filtro_de_pyme().filter(pk=diagnostico.pk).update(
        bloqueado_hasta=timezone.now() - timedelta(seconds=1), disponible_en=timezone.now() - timedelta(seconds=1))
    r = cliente.post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    assert r.json()["intento"] == 2


def reclamar(cliente):
    respuesta = cliente.post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    assert respuesta.json().get("pendiente") is True, respuesta.content
    return respuesta.json()["lease"]


def test_liberar_reintresa_con_espera_y_cierra_tras_tres_intentos(pyme_a, maquina_a):
    diagnostico = crear_diagnostico(pyme_a, maquina_a)
    cliente = cliente_de(pyme_a.pk)
    r = cliente.post("/api/interno/v1/diagnosticos/liberar/",
                     {"diagnostico_id": diagnostico.pk, "lease": reclamar(cliente)}, format="json")
    assert r.status_code == 200 and r.json()["reintentar"] is True
    diagnostico.refresh_from_db()
    assert diagnostico.bloqueado_hasta is None and diagnostico.disponible_en > timezone.now()
    assert cliente.post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json").json()["pendiente"] is False

    Diagnostico.objects.sin_filtro_de_pyme().filter(pk=diagnostico.pk).update(disponible_en=timezone.now() - timedelta(seconds=1))
    cliente.post("/api/interno/v1/diagnosticos/liberar/",
                 {"diagnostico_id": diagnostico.pk, "lease": reclamar(cliente)}, format="json")
    Diagnostico.objects.sin_filtro_de_pyme().filter(pk=diagnostico.pk).update(disponible_en=timezone.now() - timedelta(seconds=1))
    r = cliente.post("/api/interno/v1/diagnosticos/liberar/",
                     {"diagnostico_id": diagnostico.pk, "lease": reclamar(cliente)}, format="json")
    assert r.json()["reintentar"] is False
    diagnostico.refresh_from_db()
    assert diagnostico.estado == EstadoDiagnostico.INCOMPLETO


def test_solo_el_lease_que_reclamo_puede_liberar(pyme_a, maquina_a):
    """DT-89: otro worker (o uno sin lease) no puede devolver al outbox una fila ajena."""
    diagnostico = crear_diagnostico(pyme_a, maquina_a)
    cliente = cliente_de(0)
    lease = reclamar(cliente)
    assert lease

    ajeno = cliente.post("/api/interno/v1/diagnosticos/liberar/",
                         {"diagnostico_id": diagnostico.pk, "lease": "de-otro-worker"}, format="json")
    assert ajeno.status_code == 409
    diagnostico.refresh_from_db()
    assert diagnostico.bloqueado_hasta is not None

    propio = cliente.post("/api/interno/v1/diagnosticos/liberar/",
                          {"diagnostico_id": diagnostico.pk, "lease": lease}, format="json")
    assert propio.status_code == 200, propio.content
    diagnostico.refresh_from_db()
    assert diagnostico.bloqueado_hasta is None


def test_liberar_sin_lease_vigente_es_409(pyme_a, maquina_a):
    diagnostico = crear_diagnostico(pyme_a, maquina_a)
    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/liberar/",
                                   {"diagnostico_id": diagnostico.pk}, format="json")
    assert r.status_code == 409


def test_el_worker_con_pyme_cero_recibe_la_pyme_real_del_diagnostico(pyme_a, maquina_a):
    """DT-88: SA-02 con pyme=0 reclama de cualquier PYME, pero la respuesta debe llevar la de la fila."""
    crear_diagnostico(pyme_a, maquina_a)
    r = cliente_de(0).post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["pyme_id"] == pyme_a.pk


def test_el_worker_necesita_el_alcance_explicito_de_plataforma(pyme_a, maquina_a):
    """DT-104: pyme=0 por sí solo no levanta el filtro de PYME; hace falta el claim de alcance."""
    crear_diagnostico(pyme_a, maquina_a)
    r = cliente_de(0, plataforma=False).post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    assert r.status_code == 403


def test_un_token_de_plataforma_no_actua_como_una_pyme(pyme_a, maquina_a):
    """El alcance de plataforma lleva pyme=0; con una PYME en el token sería un doble papel."""
    crear_diagnostico(pyme_a, maquina_a)
    r = cliente_de(pyme_a.pk, plataforma=False).post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")
    assert r.status_code == 200  # sin claim, token normal de PYME
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-02', scope='diagnosticos:crear', pyme=pyme_a.pk, alcance='plataforma')}")
    assert c.post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json").status_code == 401


def test_un_cuerpo_que_no_es_un_objeto_es_422_y_no_un_500(pyme_a, maquina_a):
    """El cuerpo de `liberar` es un objeto; una lista JSON es una solicitud inválida, no un fallo del servidor."""
    crear_diagnostico(pyme_a, maquina_a)
    cliente = cliente_de(pyme_a.pk)
    cliente.raise_request_exception = False

    r = cliente.post("/api/interno/v1/diagnosticos/liberar/", [], format="json")

    assert r.status_code == 422, r.content


def test_reclamar_no_entrega_una_fila_que_ya_agoto_sus_intentos(pyme_a, maquina_a):
    """DT-123: el worker que muere o no puede liberar no convierte el tope en una ficción."""
    diagnostico = crear_diagnostico(pyme_a, maquina_a)
    Diagnostico.objects.sin_filtro_de_pyme().filter(pk=diagnostico.pk).update(
        intentos=3, lease="viejo", bloqueado_hasta=timezone.now() - timedelta(seconds=1))

    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/reclamar/", {}, format="json")

    assert r.json() == {"pendiente": False}
    diagnostico.refresh_from_db()
    assert diagnostico.estado == EstadoDiagnostico.INCOMPLETO and diagnostico.intentos == 3
