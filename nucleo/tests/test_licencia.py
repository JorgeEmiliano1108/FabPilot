"""P-S22 · DT-143 / RF-36: cada PYME registra hasta su límite de Máquinas; el Administrador lo amplía y le pone vencimiento."""
import threading
import time
from datetime import timedelta

import pytest
from django.db import connections
from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.activos.models import Maquina
from aplicaciones.cuentas.models import Usuario
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol

MAQUINAS = "/api/v1/maquinas/"
ALTA_DEL_ADMINISTRADOR = "/api/observacion/v1/maquinas/"


def alta(n):
    return {"nombre": f"Torno {n}", "fecha_compra": "2026-01-15"}


@pytest.fixture
def tecnico(crear_usuario, cliente_de, pyme_a):
    return cliente_de(crear_usuario(Rol.TECNICO, pyme_a))


@pytest.fixture
def administrador(crear_usuario, cliente_de):
    return cliente_de(crear_usuario(Rol.ADMINISTRADOR, None, email="admin@prueba.mx"))


def licencia(pyme):
    return f"/api/observacion/v1/pymes/{pyme.pk}/licencia/"


def test_la_sexta_maquina_se_rechaza_con_un_mensaje_claro(tecnico, pyme_a):
    for n in range(5):
        assert tecnico.post(MAQUINAS, alta(n), format="json").status_code == 201

    r = tecnico.post(MAQUINAS, alta(6), format="json")

    assert r.status_code == 409, r.content
    assert "5 máquinas" in r.json()["detail"]
    assert Maquina.objects.de(pyme_a).count() == 5


def test_la_ruta_del_administrador_respeta_el_mismo_limite(administrador, pyme_a):
    cuerpo = {"pyme": pyme_a.pk, "umbral": "0.70", "fecha_compra": "2026-01-15"}
    for n in range(5):
        assert administrador.post(ALTA_DEL_ADMINISTRADOR, {**cuerpo, "nombre": f"M{n}"}, format="json").status_code == 201

    r = administrador.post(ALTA_DEL_ADMINISTRADOR, {**cuerpo, "nombre": "M6"}, format="json")

    assert r.status_code == 409, r.content
    assert Maquina.objects.de(pyme_a).count() == 5


def test_el_alta_del_administrador_tambien_exige_la_fecha_de_compra(administrador, pyme_a):
    r = administrador.post(ALTA_DEL_ADMINISTRADOR, {"pyme": pyme_a.pk, "nombre": "M", "umbral": "0.70"}, format="json")
    assert r.status_code == 400 and "fecha_compra" in r.json()["campos"]


def test_el_administrador_amplia_el_limite_y_lo_ve_en_la_lista(administrador, tecnico, pyme_a):
    r = administrador.post(licencia(pyme_a), {"limite_maquinas": 6, "vence": None}, format="json")
    assert r.status_code == 200, r.content
    for n in range(6):
        assert tecnico.post(MAQUINAS, alta(n), format="json").status_code == 201

    fila = next(p for p in administrador.get("/api/observacion/v1/pymes/").json()["results"] if p["id"] == pyme_a.pk)
    assert (fila["limite_maquinas"], fila["maquinas"], fila["licencia_vence"]) == (6, 6, None)


def test_con_la_licencia_vencida_no_hay_altas_pero_los_paros_siguen(administrador, tecnico, pyme_a, maquina_a):
    ayer = (timezone.localdate() - timedelta(days=1)).isoformat()
    assert administrador.post(licencia(pyme_a), {"limite_maquinas": 5, "vence": ayer}, format="json").status_code == 200

    r = tecnico.post(MAQUINAS, alta(1), format="json")
    paro = tecnico.post("/api/v1/paros/", {"maquina": maquina_a.pk, "inicio": timezone.now().isoformat(),
                                           "tipo": "no_planificado", "causa": "Ruido"}, format="json")

    assert r.status_code == 409 and "venció" in r.json()["detail"]
    assert paro.status_code == 201, paro.content
    assert tecnico.get("/api/v1/mantenimiento/").status_code == 200


def test_quien_ya_tiene_mas_maquinas_las_conserva(tecnico, pyme_a):
    Maquina.objects.bulk_create([Maquina(pyme=pyme_a, nombre=f"Antigua {n}", umbral="0.70") for n in range(7)])

    assert tecnico.post(MAQUINAS, alta(1), format="json").status_code == 409
    assert tecnico.get(MAQUINAS).json()["count"] == 7


def test_el_tecnico_no_cambia_la_licencia(tecnico, pyme_a):
    assert tecnico.post(licencia(pyme_a), {"limite_maquinas": 99, "vence": None}, format="json").status_code == 403


def test_una_licencia_con_datos_invalidos_no_se_guarda(administrador, pyme_a):
    for cuerpo in ({"limite_maquinas": -1, "vence": None}, {"limite_maquinas": "muchas"}, {}):
        assert administrador.post(licencia(pyme_a), cuerpo, format="json").status_code == 400, cuerpo
    assert administrador.post("/api/observacion/v1/pymes/999999/licencia/", {"limite_maquinas": 5, "vence": None},
                              format="json").status_code == 404


def en_otra_conexion(funcion):
    """Cada hilo tiene su propia conexión en autoconfirmación: lo que escribe lo ven los demás, fuera de la
    transacción de la prueba."""
    salida = []

    def correr():
        try:
            salida.append(funcion())
        finally:
            connections.close_all()

    hilo = threading.Thread(target=correr)
    hilo.start()
    hilo.join(timeout=20)
    return salida[0]


@pytest.fixture
def pyme_confirmada():
    def crear():
        pyme = Pyme.objects.create(nombre="Concurrencia", limite_maquinas=1)
        return pyme, Usuario.objects.create_user("hilos@prueba.mx", "Clave-desechable-1234!", nombre="T",
                                                 rol=Rol.TECNICO, pyme=pyme)

    def borrar():
        Maquina.objects.de(pyme).delete()
        usuario.delete()
        pyme.delete()

    pyme, usuario = en_otra_conexion(crear)
    yield pyme, usuario
    en_otra_conexion(borrar)


@pytest.mark.django_db  # crea la base de prueba aunque esta prueba corra sola
def test_dos_altas_simultaneas_no_rebasan_el_limite(pyme_confirmada, monkeypatch):
    pyme, usuario = pyme_confirmada
    guardar = Maquina.save

    def guardar_despacio(self, *args, **kwargs):
        time.sleep(0.4)  # sin candado, las dos peticiones contarían cero antes de que la otra guarde
        guardar(self, *args, **kwargs)

    monkeypatch.setattr(Maquina, "save", guardar_despacio)
    estados = []

    def pedir(n):
        cliente = APIClient()
        cliente.force_authenticate(usuario)
        try:
            estados.append(cliente.post(MAQUINAS, alta(n), format="json").status_code)
        finally:
            connections.close_all()

    hilos = [threading.Thread(target=pedir, args=(n,)) for n in range(2)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(timeout=20)

    assert sorted(estados) == [201, 409]
    assert Maquina.objects.de(pyme).count() == 1
