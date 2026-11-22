"""PL-32 / RF-18 / ADR 0020 / P-I06 [propuesto]: importar el historial de paros desde un CSV, en dos pasos (vista previa y confirmación), solo el
Administrador. La vista previa no escribe nada; la confirmación escribe los paros nuevos y UNA entrada de bitácora en una sola transacción y
solo si el archivo es el mismo que se previsualizó (huella). Reimportar el mismo archivo no duplica. La PYME sale del token, nunca del archivo."""
import hashlib

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from rest_framework.test import APIClient

from aplicaciones.bitacora.models import Entrada
from aplicaciones.paros.importacion import LIMITE_BYTES, validar
from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol
from tests.claves import token as firmar

URL = "/api/v1/paros/importar/"
CABECERA = "maquina,tipo,causa,inicio,fin"
F1 = "Torno CNC 03,no_planificado,Rodamiento del husillo,2026-10-25T08:00:00-06:00,2026-10-25T10:30:00-06:00"
F2 = "Torno CNC 03,planificado,Cambio de herramienta,2026-10-26T08:00:00-06:00,"


def archivo(*filas, cabecera=CABECERA, nombre="paros.csv"):
    return SimpleUploadedFile(nombre, ("\n".join([cabecera, *filas]) + "\n").encode(), content_type="text/csv")


def huella_de(*filas, cabecera=CABECERA):
    return hashlib.sha256(("\n".join([cabecera, *filas]) + "\n").encode()).hexdigest()


@pytest.fixture
def admin(crear_usuario, pyme_a):
    return crear_usuario(Rol.ADMIN, pyme_a, "admin@prueba.mx")


@pytest.fixture
def cliente(cliente_de, admin):
    return cliente_de(admin)


def previa(cliente, *filas, **kw):
    return cliente.post(URL, {"archivo": archivo(*filas, **kw)}, format="multipart")


def confirmar(cliente, *filas, huella=None, **kw):
    return cliente.post(URL, {"archivo": archivo(*filas, **kw), "huella": huella or huella_de(*filas)}, format="multipart")


def nada_escrito(pyme):
    return Paro.objects.de(pyme).count() == 0 and Entrada.objects.de(pyme).count() == 0


# --- Vista previa -----------------------------------------------------------------------------------------------------------------------
def test_la_vista_previa_cuenta_y_no_escribe_nada(cliente, pyme_a, maquina_a):
    r = previa(cliente, F1, F2, "Torno ajeno,planificado,Falla,2026-10-25T08:00:00Z,")
    assert r.status_code == 200
    j = r.json()
    assert (j["confirmada"], j["nuevas"], j["ya_existentes"], j["importadas"], j["errores_total"]) == (False, 2, 0, 0, 1)
    assert j["errores"] == [{"fila": 4, "columna": "maquina", "motivo": j["errores"][0]["motivo"]}]
    assert j["huella"] == huella_de(F1, F2, "Torno ajeno,planificado,Falla,2026-10-25T08:00:00Z,")
    assert nada_escrito(pyme_a)


# --- Confirmación -----------------------------------------------------------------------------------------------------------------------
def test_la_confirmacion_escribe_los_paros_y_una_sola_entrada_de_bitacora(cliente, admin, pyme_a, maquina_a):
    r = confirmar(cliente, F1, F2)
    assert r.status_code == 200 and r.json()["confirmada"] is True and r.json()["importadas"] == 2
    paros = {p.causa: p for p in Paro.objects.de(pyme_a)}
    p = paros["Rodamiento del husillo"]
    assert (p.pyme, p.maquina, p.tipo, p.registrado_por) == (pyme_a, maquina_a, "no_planificado", admin)
    assert p.inicio.isoformat() == "2026-10-25T14:00:00+00:00" and p.fin.isoformat() == "2026-10-25T16:30:00+00:00"
    assert p.captured_at == p.inicio and paros["Cambio de herramienta"].fin is None
    [e] = Entrada.objects.de(pyme_a)
    assert (e.actor_tipo, e.usuario) == ("persona", admin) and e.referencia == "importacion:" + huella_de(F1, F2)[:16] and "2" in e.accion


def test_reimportar_el_mismo_archivo_no_duplica_ni_escribe_otra_entrada(cliente, pyme_a, maquina_a):
    assert confirmar(cliente, F1, F2).json()["importadas"] == 2
    r = confirmar(cliente, F1, F2)
    assert r.status_code == 200 and (r.json()["importadas"], r.json()["ya_existentes"]) == (0, 2)
    assert Paro.objects.de(pyme_a).count() == 2 and Entrada.objects.de(pyme_a).count() == 1


def test_la_entrada_de_la_importacion_queda_correlacionada_con_la_peticion(cliente, pyme_a, maquina_a):
    r = cliente.post(URL, {"archivo": archivo(F1, F2), "huella": huella_de(F1, F2)}, format="multipart",
                     HTTP_X_REQUEST_ID="importacion-123")
    assert r.status_code == 200
    [e] = Entrada.objects.de(pyme_a)
    assert (e.accion, e.referencia, e.request_id) == (
        "importar historial de paros (2)", "importacion:" + huella_de(F1, F2)[:16], "importacion-123")


def test_un_paro_registrado_desde_la_app_no_se_pisa_ni_se_duplica(cliente, admin, pyme_a, maquina_a):
    f = validar(archivo(F1).read(), frozenset({"Torno CNC 03"})).validas[0]
    Paro.objects.create(pyme=pyme_a, maquina=maquina_a, inicio=f.inicio, fin=None, tipo=f.tipo, causa="Registrado en planta", captured_at=f.inicio, registrado_por=admin)
    r = confirmar(cliente, F1, F2)
    assert (r.json()["importadas"], r.json()["ya_existentes"]) == (1, 1)
    assert Paro.objects.de(pyme_a).get(inicio=f.inicio).causa == "Registrado en planta"


def test_las_filas_invalidas_no_entran_y_las_validas_si(cliente, pyme_a, maquina_a):
    r = confirmar(cliente, F1, "Torno ajeno,planificado,Falla,2026-10-25T08:00:00Z,", F2)
    j = r.json()
    assert r.status_code == 200 and j["importadas"] == 2 and [e["fila"] for e in j["errores"]] == [3]
    assert Paro.objects.de(pyme_a).count() == 2


def test_la_huella_distinta_se_rechaza_y_no_se_escribe_nada(cliente, pyme_a, maquina_a):
    r = confirmar(cliente, F1, F2, huella=huella_de(F1))
    assert r.status_code == 409 and nada_escrito(pyme_a)


@pytest.mark.parametrize("huella", ["", "no-es-un-hash", "A" * 64, "a" * 63])
def test_una_huella_vacia_o_mal_formada_es_400_y_no_confirma_nada(huella, cliente, pyme_a, maquina_a):
    r = cliente.post(URL, {"archivo": archivo(F1), "huella": huella}, format="multipart")
    assert r.status_code == 400 and nada_escrito(pyme_a)


# --- Archivo y esquema -------------------------------------------------------------------------------------------------------------------
def test_una_columna_pyme_en_el_archivo_rechaza_todo_con_422(cliente, pyme_a, maquina_a):
    cabecera, fila = CABECERA + ",pyme", F1 + ",1"
    for r in (previa(cliente, fila, cabecera=cabecera), confirmar(cliente, fila, cabecera=cabecera, huella=huella_de(fila, cabecera=cabecera))):
        assert r.status_code == 422 and r.json()["errores"][0]["columna"] == "pyme"
    assert nada_escrito(pyme_a)


def test_sin_archivo_es_400(cliente):
    assert cliente.post(URL, {}, format="multipart").status_code == 400


def test_un_archivo_que_pasa_del_limite_es_422_sin_llegar_a_analizarse_y_no_escribe(cliente, pyme_a, maquina_a, monkeypatch):
    def no_debe_llamarse(*a, **k):
        raise AssertionError("se analizó un archivo que ya pasaba del límite")
    monkeypatch.setattr("aplicaciones.paros.importar.importacion.validar", no_debe_llamarse)
    grande = SimpleUploadedFile("grande.csv", b"a" * (LIMITE_BYTES + 1), content_type="text/csv")
    r = cliente.post(URL, {"archivo": grande}, format="multipart")
    assert r.status_code == 422 and nada_escrito(pyme_a)


def test_el_cuerpo_json_no_se_acepta(cliente):
    assert cliente.post(URL, {"archivo": "x"}, format="json").status_code == 415


# --- Aislamiento y permisos --------------------------------------------------------------------------------------------------------------
def test_la_pyme_sale_del_token_y_otra_pyme_no_ve_ni_recibe_nada(cliente_de, crear_usuario, pyme_a, pyme_b, maquina_a, maquina_b):
    cliente_b = cliente_de(crear_usuario(Rol.ADMIN, pyme_b, "admin-b@prueba.mx"))
    r = confirmar(cliente_b, F1.replace("Torno CNC 03", "Torno ajeno"))                 # una máquina de B
    assert r.json()["importadas"] == 1 and Paro.objects.de(pyme_b).count() == 1 and Paro.objects.de(pyme_a).count() == 0
    r = confirmar(cliente_b, F1)                                                        # «Torno CNC 03» es de A: para B no existe
    assert r.json()["importadas"] == 0 and r.json()["errores_total"] == 1 and Paro.objects.de(pyme_a).count() == 0


def test_dos_pymes_con_una_maquina_del_mismo_nombre_importan_cada_una_lo_suyo(cliente_de, crear_usuario, pyme_a, pyme_b, maquina_a):
    from aplicaciones.activos.models import Maquina
    from decimal import Decimal
    Maquina.objects.create(pyme=pyme_b, nombre="Torno CNC 03", umbral=Decimal("0.50"))
    assert confirmar(cliente_de(crear_usuario(Rol.ADMIN, pyme_a, "a@prueba.mx")), F1).json()["importadas"] == 1
    assert confirmar(cliente_de(crear_usuario(Rol.ADMIN, pyme_b, "b@prueba.mx")), F1).json()["importadas"] == 1
    assert Paro.objects.de(pyme_a).count() == 1 and Paro.objects.de(pyme_b).count() == 1


@pytest.mark.parametrize("rol", [Rol.TECNICO, Rol.OPERADOR_PLATAFORMA])
def test_los_demas_roles_reciben_403_y_no_cambia_nada(rol, crear_usuario, cliente_de, pyme_a, maquina_a):
    u = crear_usuario(rol, None if rol == Rol.OPERADOR_PLATAFORMA else pyme_a, "otro@prueba.mx")
    assert confirmar(cliente_de(u), F1).status_code == 403 and nada_escrito(pyme_a)


def test_sin_sesion_es_401_y_un_token_de_servicio_tambien(pyme_a, maquina_a):
    assert APIClient().post(URL, {"archivo": archivo(F1)}, format="multipart").status_code == 401
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer " + firmar("SA-02", scope="borradores:decidir", pyme=pyme_a.pk))
    assert c.post(URL, {"archivo": archivo(F1)}, format="multipart").status_code == 401 and nada_escrito(pyme_a)


# --- Transacción -------------------------------------------------------------------------------------------------------------------------
def test_un_fallo_al_escribir_la_bitacora_no_deja_ningun_paro(cliente, pyme_a, maquina_a, monkeypatch):
    def fallar(self, *a, **k):
        raise RuntimeError("fallo inyectado en la bitácora")
    monkeypatch.setattr(Entrada, "save", fallar)
    assert confirmar(cliente, F1, F2).status_code == 500
    monkeypatch.undo()
    assert nada_escrito(pyme_a)                                    # los paros ya insertados se deshicieron con la transacción


def test_una_importacion_simultanea_del_mismo_archivo_da_409_y_no_deja_nada(cliente, pyme_a, maquina_a, monkeypatch):
    """Dos confirmaciones a la vez: la restricción única de `uuid_cliente` decide cuál gana; la otra recibe 409 y no escribe nada."""
    def choque(self, *a, **k):
        raise IntegrityError("duplicate key value violates unique constraint")
    monkeypatch.setattr("django.db.models.query.QuerySet.bulk_create", choque)
    assert confirmar(cliente, F1, F2).status_code == 409
    monkeypatch.undo()
    assert nada_escrito(pyme_a)
