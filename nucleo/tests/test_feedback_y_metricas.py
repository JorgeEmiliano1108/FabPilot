"""S7 - Feedback humano y metricas tipo Lanham, aisladas por PYME."""
import io
from decimal import Decimal

import pytest
from django.apps import apps
from django.core.management import call_command
from nucleo_comun.roles import Rol
from rest_framework import status

URL = "/api/v1/feedback/"
METRICAS = "/api/v1/metricas/calidad/"


def modelo(nombre):
    app, nombre = nombre.split(".")
    return apps.get_model(app, nombre)


@pytest.fixture
def alerta(pyme_a, maquina_a):
    return modelo("alertas.Alerta").objects.create(
        pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.85"), umbral=maquina_a.umbral)


def crear_diagnostico(pyme, alerta, estado, con_evidencia=False):
    diag = modelo("alertas.Diagnostico").objects.create(
        pyme=pyme, alerta=alerta, estado=estado, causa_probable="Desgaste del rodamiento")
    if con_evidencia:
        modelo("alertas.Evidencia").objects.create(
            pyme=pyme, diagnostico=diag, tipo="manual", referencia="M-11#p14",
            resumen="Cambiar aceite", fuente="Manual VF-2", pagina=14)
    return diag


def test_r01_y_r04_dejan_utilidad_y_r01_correccion(cliente_de, crear_usuario, pyme_a, alerta, crear_borrador, maquina_a):
    borrador = crear_borrador(pyme_a, maquina_a)
    for rol in (Rol.ADMIN, Rol.TECNICO):
        cliente = cliente_de(crear_usuario(rol, pyme_a, email=f"s7-{rol}@prueba.mx"))
        r = cliente.post(URL, {"tipo": "utilidad", "referencia_id": alerta.pk,
                               "valor": "util", "nota": "Laura Ríos laura@ejemplo.mx"}, format="json")
        assert r.status_code == status.HTTP_201_CREATED, r.content
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    r = admin.post(URL, {"tipo": "repuesto", "referencia_id": borrador.pk,
                         "valor": "correcto"}, format="json")
    assert r.status_code == status.HTTP_201_CREATED, r.content


def test_r04_no_puede_opinar_del_repuesto(cliente_de, crear_usuario, pyme_a, alerta, crear_borrador, maquina_a):
    borrador = crear_borrador(pyme_a, maquina_a)
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = tecnico.post(URL, {"tipo": "repuesto", "referencia_id": borrador.pk,
                           "valor": "correcto"}, format="json")
    assert r.status_code == 403
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_un_valor_que_no_corresponde_al_tipo_es_400_en_problem_json(cliente_de, crear_usuario, pyme_a, alerta):
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    r = admin.post(URL, {"tipo": "utilidad", "referencia_id": alerta.pk, "valor": "correcto"}, format="json")
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_un_feedback_por_persona_y_contexto(cliente_de, crear_usuario, pyme_a, alerta):
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    cuerpo = {"tipo": "utilidad", "referencia_id": alerta.pk, "valor": "util"}
    assert admin.post(URL, cuerpo, format="json").status_code == 201
    repetido = admin.post(URL, cuerpo, format="json")
    assert repetido.status_code == 409
    assert repetido["Content-Type"].startswith("application/problem+json"), repetido["Content-Type"]


def test_la_nota_se_enmascara(cliente_de, crear_usuario, pyme_a, alerta):
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    admin.post(URL, {"tipo": "utilidad", "referencia_id": alerta.pk, "valor": "util",
                     "nota": "Laura Ríos laura@ejemplo.mx 55 1234 5678"}, format="json")
    nota = modelo("feedback.Feedback").objects.de(pyme_a).get().nota
    assert "Laura" not in nota and "laura@ejemplo.mx" not in nota and "55 1234" not in nota


def test_otra_pyme_no_puede_opinar(cliente_de, crear_usuario, pyme_a, pyme_b, alerta):
    otra = cliente_de(crear_usuario(Rol.ADMIN, pyme_b, email="s7-otra@prueba.mx"))
    assert otra.post(URL, {"tipo": "utilidad", "referencia_id": alerta.pk,
                           "valor": "util"}, format="json").status_code == 404


def test_metricas_aggregan_y_se_acotan_a_la_pyme(cliente_de, crear_usuario, pyme_a, alerta):
    crear_diagnostico(pyme_a, alerta, "completo", con_evidencia=True)
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    admin.post(URL, {"tipo": "utilidad", "referencia_id": alerta.pk, "valor": "util"}, format="json")

    r = admin.get(METRICAS)
    assert r.status_code == 200, r.content
    datos = r.json()
    assert datos["diagnosticos"]["total"] == 1
    assert datos["diagnosticos"]["completos"] == 1
    assert datos["citas_validas_pct"] == 100.0
    assert datos["utilidad"]["util"] == 1 and datos["utilidad"]["ratio"] == 1.0
    assert datos["correccion_repuesto"]["correcto"] == 0
    assert datos["latencia_p95_ms"] is None


def test_r04_y_r05_no_ven_metricas(cliente_de, crear_usuario, pyme_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert tecnico.get(METRICAS).status_code == 403
    vigilante = modelo("cuentas.Usuario").objects.create_user(
        email="s7-vigilante@prueba.mx", password="contrasena-solo-para-pruebas-1",
        nombre="Vigilante", rol="R-05", pyme=None)
    assert cliente_de(vigilante).get(METRICAS).status_code == 403


def test_export_anonimizado_no_fuga_pii(pyme_a, alerta):
    crear_diagnostico(pyme_a, alerta, "completo", con_evidencia=True)
    salida = io.StringIO()
    call_command("exportar_dataset_calidad", stdout=salida)
    contenido = salida.getvalue()
    assert "laura@ejemplo.mx" not in contenido
    assert "Metalmecánica" not in contenido
    assert '"diagnostico"' in contenido and '"estado"' in contenido
def test_latencia_p95_sale_de_los_diagnosticos(cliente_de, crear_usuario, pyme_a, maquina_a):
    for ms in (100, 200, 300, 400, 1000):
        alerta = modelo("alertas.Alerta").objects.create(
            pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.85"), umbral=maquina_a.umbral)
        crear_diagnostico(pyme_a, alerta, "completo", con_evidencia=True)
        modelo("alertas.Diagnostico").objects.de(pyme_a).filter(alerta=alerta).update(duracion_ms=ms)
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    assert admin.get(METRICAS).json()["latencia_p95_ms"] == 1000

