"""P-E04 (alcance verificable en backend): login → Paro → Alerta → Borrador →
aprobación R-01 → Bitácora → Historial → Informe.

Flutter y NVIDIA NIM no están disponibles en este entorno, así que el recorrido de UI
y la llamada real a NIM se declaran «no verificables en esta entrega» en la Matriz §9.3.
Este prueba cubre todo lo que sí se puede demostrar de punta a punta con tokens reales.
"""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.bitacora.models import Entrada
from aplicaciones.ordenes.models import Borrador
from tests.claves import token as firmar

CLAVE = "contrasena-solo-para-pruebas-1"


def cliente(usuario):
    c = APIClient()
    r = c.post("/api/v1/auth/token/", {"email": usuario.email, "password": CLAVE}, format="json")
    assert r.status_code == 200, r.content
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    return c


def servicio(cuenta, alcance, pyme_id):
    c = APIClient()
    tk = firmar(cuenta, scope=alcance, pyme=pyme_id)
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    return c


def test_recorrido_completo_verificable(crear_usuario, pyme_a, maquina_a):
    admin = crear_usuario("R-01", pyme_a)
    tecnico = crear_usuario("R-04", pyme_a, email="tecnico-e2e@prueba.mx")
    c_admin, c_tecnico = cliente(admin), cliente(tecnico)

    # 1. Paro en línea (RF-05) con fin posterior al inicio.
    inicio = timezone.now() - timedelta(hours=2)
    r = c_tecnico.post("/api/v1/paros/", {
        "maquina": maquina_a.pk, "inicio": inicio.isoformat(), "fin": (inicio + timedelta(hours=1)).isoformat(),
        "tipo": "no_planificado", "causa": "Ruido en husillo",
    }, format="json")
    assert r.status_code == 201, r.content
    paro_id = r.json()["id"]

    # 2. El riesgo supera el umbral: C-05 crea la Alerta por la API interna (SA-03).
    r = servicio("SA-03", "alertas:crear", pyme_a.pk).post("/api/interno/v1/alertas/", {
        "maquina_id": maquina_a.pk, "puntaje": 0.85, "umbral": 0.70,
    }, format="json")
    assert r.status_code == 201, r.content
    alerta_id = r.json()["id"]

    # 3. AG-04 crea el Borrador (T-05), respetando el Límite de monto y escribiendo bitácora.
    from aplicaciones.componentes.models import Repuesto
    repuesto = Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento 6205", precio=Decimal("1250.00"), aprobado=True)
    r = servicio("SA-02", "borradores:crear", pyme_a.pk).post("/api/interno/v1/borradores/", {
        "alerta_id": alerta_id, "repuesto_id": repuesto.pk, "cantidad": 2, "traza_id": "e" * 32,
    }, format="json")
    assert r.status_code == 201, r.content
    borrador_id = r.json()["id"]
    assert Borrador.objects.de(pyme_a).get(pk=borrador_id).estado == "pendiente"

    # 4. Solo el Administrador (R-01) decide, en la API de usuario.
    assert c_tecnico.post(f"/api/v1/borradores/{borrador_id}/aprobar/").status_code == 403
    assert c_admin.post(f"/api/v1/borradores/{borrador_id}/aprobar/").status_code == 200
    assert Borrador.objects.de(pyme_a).get(pk=borrador_id).estado == "aprobado"

    # 5. Bitácora técnica del Técnico e informe descargable.
    assert c_tecnico.post("/api/v1/bitacora/", {"maquina": maquina_a.pk, "accion": "Revisión de husillo"}, format="json").status_code == 201
    informe = c_tecnico.get("/api/v1/informes/tecnico/", {"maquina_id": maquina_a.pk})
    assert informe.status_code == 200 and "Ruido en husillo" in informe.content.decode()

    # 6. Historial por máquina.
    historial = c_tecnico.get("/api/v1/paros/", {"maquina_id": maquina_a.pk})
    assert historial.status_code == 200 and [p["id"] for p in historial.json()["paros"]] == [paro_id]

    # 7. La bitácora de solo inserción conserva la acción del agente y la de la persona.
    acciones = list(Entrada.objects.de(pyme_a).values_list("actor_tipo", "accion"))
    assert ("agente", "crear borrador") in acciones
    assert ("persona", "aprobar borrador") in acciones
