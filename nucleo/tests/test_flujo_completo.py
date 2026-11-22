"""C-0 / RF-01…RF-12: prueba de flujo completo del backend (smoke end-to-end).

Une en una sola petición encadenada lo que el resto de pruebas cubre por dominios aislados:
un Administrador entra, SA-03 crea una alerta que notifica, SA-02 crea un borrador por T-05,
el Administrador lo aprueba, el tablero lo refleja y la bitácora conserva las acciones con el
mismo `X-Request-ID`. Sin esto, cada pieza puede estar verde mientras el flujo está roto.
"""
import time

from rest_framework.test import APIClient

from aplicaciones.alertas.models import Alerta
from aplicaciones.bitacora.models import Entrada
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.ordenes.models import Borrador
from nucleo_comun.roles import Rol
from tests.claves import token as firmar

TRAZA = "traza-e2e-20261121abcdef"


def servicio(cuenta, scope, pyme_id):
    c = APIClient()
    tk = firmar(cuenta, scope=scope, pyme=pyme_id, exp=int(time.time()) + 300)
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}", HTTP_X_REQUEST_ID=TRAZA)
    return c


def test_flujo_completo_alerta_notificacion_borrador_aprobacion_tablero_bitacora(
    crear_usuario, pyme_a, maquina_a
):
    admin = crear_usuario(Rol.ADMIN, pyme_a)
    web = APIClient()

    # 1. Acceso con la cuenta de la demo (RF-01); el proxy C-02 propaga X-Request-ID (S3)
    r = web.post("/api/v1/auth/token/",
                 {"email": admin.email, "password": "contrasena-solo-para-pruebas-1"},
                 format="json", HTTP_X_REQUEST_ID=TRAZA)
    assert r.status_code == 200
    web.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}", HTTP_X_REQUEST_ID=TRAZA)

    # 2. SA-03 crea la alerta (RF-06, F-2)
    sa03 = servicio("SA-03", "alertas:crear", pyme_a.pk)
    r = sa03.post("/api/interno/v1/alertas/", {"maquina_id": maquina_a.pk, "puntaje": 0.85}, format="json")
    assert r.status_code == 201, r.content
    alerta = Alerta.objects.sin_filtro_de_pyme().get()

    # 3. La alerta notifica al administrador (RF-12, F-8)
    assert Notificacion.objects.de(pyme_a).filter(usuario=admin, alerta=alerta).count() == 1

    # 4. SA-02 consulta el catálogo y crea un borrador por T-04/T-05 (RF-07/RF-08, F-5)
    from aplicaciones.alertas.models import Repuesto
    repuesto = Repuesto.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="R-E2E", nombre="Rodamiento E2E", precio=1250,
        creado_por_tipo="persona", creado_por=str(admin.pk),
    )
    sa02_buscar = servicio("SA-02", "repuestos:buscar", pyme_a.pk)
    r = sa02_buscar.get("/api/interno/v1/repuestos/", {"texto": "rodamiento"})
    assert r.status_code == 200 and any(x["id"] == repuesto.pk for x in r.json())
    sa02 = servicio("SA-02", "borradores:crear", pyme_a.pk)
    r = sa02.post("/api/interno/v1/borradores/",
                  {"alerta_id": alerta.pk, "repuesto_id": repuesto.pk, "cantidad": 1}, format="json")
    assert r.status_code == 201, r.content
    borrador = Borrador.objects.sin_filtro_de_pyme().get()

    # 5. El administrador aprueba (RF-09, P-S07)
    r = web.post(f"/api/v1/borradores/{borrador.pk}/aprobar/", {}, format="json")
    assert r.status_code == 200 and r.json()["estado"] == "aprobado"

    # 6. El tablero lo refleja (RF-10)
    r = web.get("/api/v1/tablero/")
    assert r.status_code == 200 and "horas_paro_no_planificado" in r.json()

    # 7. Las notificaciones se marcan leídas (RF-12, F-8): una por alerta y una por borrador
    assert Notificacion.objects.de(pyme_a).filter(usuario=admin).count() == 2
    assert web.post("/api/v1/notificaciones/leer-todas/", {}, format="json").status_code == 200
    assert not Notificacion.objects.de(pyme_a).filter(usuario=admin, leida=False).exists()

    # 8. La bitácora conserva las acciones de agente y la decisión, con la MISMA traza (RF-11, F-6)
    entradas = Entrada.objects.de(pyme_a).order_by("id")
    acciones = [e.accion for e in entradas]
    assert "crear alerta por prediccion" in acciones
    assert "crear borrador por agente" in acciones
    assert "aprobar borrador" in acciones
    assert all(e.request_id == TRAZA for e in entradas), [e.request_id for e in entradas]
    assert all(e.traza_id == TRAZA for e in entradas if e.actor_tipo == "agente")
