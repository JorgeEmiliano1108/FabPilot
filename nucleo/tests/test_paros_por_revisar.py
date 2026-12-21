"""DT-121 / Matriz §3.3: un paro con reloj desfasado no entra al análisis hasta que el Administrador lo confirma."""
from datetime import timedelta

import pytest
from django.utils import timezone

from aplicaciones.activos.tablero import calcular_tablero
from aplicaciones.alertas.evidencia import referencias_verificables
from aplicaciones.bitacora.models import Entrada
from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol
from tests.claves import ClienteDeServicio


@pytest.fixture
def marcado(pyme_a, maquina_a, crear_usuario):
    inicio = timezone.now() - timedelta(hours=2)
    return Paro.objects.create(
        pyme=pyme_a, maquina=maquina_a, inicio=inicio, fin=inicio + timedelta(hours=1), tipo="no_planificado",
        causa="Ruido", captured_at=inicio, requiere_revision=True,
        registrado_por=crear_usuario(Rol.TECNICO, pyme_a, email="marca@prueba.mx"))


def cuenta_para_el_analisis(paro):
    cita = {"referencia": f"P-{paro.pk}", "tipo": "paro"}
    return referencias_verificables(paro.pyme_id, paro.maquina_id, [cita]), calcular_tablero(pyme=paro.pyme)["sin_datos"]


def test_un_paro_por_revisar_no_entra_a_indicadores_ni_se_puede_citar(marcado):
    assert cuenta_para_el_analisis(marcado) == (False, True)


def test_el_administrador_lo_confirma_y_entra_al_analisis(marcado, crear_usuario, cliente_de, pyme_a):
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a, email="revisa@prueba.mx"))

    r = admin.patch(f"/api/v1/paros/{marcado.pk}/revisar/", {}, format="json")

    assert r.status_code == 200 and r.json()["requiere_revision"] is False
    assert cuenta_para_el_analisis(marcado) == (True, False)
    assert Entrada.objects.de(pyme_a).filter(referencia=f"paro:{marcado.pk}").count() == 1
    assert admin.patch(f"/api/v1/paros/{marcado.pk}/revisar/", {}, format="json").status_code == 409


def test_el_tecnico_no_puede_confirmar_y_el_historial_muestra_la_marca(marcado, crear_usuario, cliente_de, pyme_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="no-revisa@prueba.mx"))

    assert tecnico.patch(f"/api/v1/paros/{marcado.pk}/revisar/", {}, format="json").status_code == 403
    [fila] = tecnico.get("/api/v1/paros/").json()["paros"]
    assert fila["requiere_revision"] is True


def test_un_paro_por_revisar_no_llega_al_asistente_ni_al_informe(marcado, crear_usuario, cliente_de, pyme_a, maquina_a):
    agente = ClienteDeServicio("SA-02", scope="paros:leer", pyme=pyme_a.pk)
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a, email="informe@prueba.mx"))

    historial = agente.get(f"/api/interno/v1/paros/?maquina_id={maquina_a.pk}")
    informe = admin.get(f"/api/v1/informes/tecnico/?maquina_id={maquina_a.pk}")

    assert historial.status_code == 200 and historial.json()["paros"] == []
    assert informe.status_code == 200 and "Ruido" not in informe.content.decode()
