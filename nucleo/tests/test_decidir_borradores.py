"""S4 / PL-13 / RF-09 / RF-11 / DT-37 / DT-38 / P-S07: solo el Administrador (R-01) aprueba o rechaza un borrador, una sola vez, en una transacción que
escribe el estado, la decisión y la entrada de bitácora juntos, o nada. Dos decisiones simultáneas no pueden ganar las dos (select_for_update)."""
import threading

import pytest
from django.db import connection, connections
from rest_framework.test import APIClient

from aplicaciones.bitacora.models import Entrada
from aplicaciones.ordenes.models import Aprobacion, Borrador
from nucleo_comun.roles import Rol
from tests.claves import token as firmar

MAL_ROLES = [Rol.TECNICO, Rol.OPERADOR_PLATAFORMA]      # los demás roles: R-04 y R-05


def url(borrador_id, accion):
    return f"/api/v1/borradores/{borrador_id}/{accion}/"


def sin_efectos(pyme, borrador):
    """Nada cambió: sigue pendiente y no hay decisión ni entrada de bitácora."""
    borrador.refresh_from_db()
    return (borrador.estado, Aprobacion.objects.de(pyme).count(), Entrada.objects.de(pyme).count()) == ("pendiente", 0, 0)


@pytest.fixture
def admin(crear_usuario, pyme_a):
    return crear_usuario(Rol.ADMIN, pyme_a, "admin@prueba.mx")


@pytest.fixture
def otro_admin(crear_usuario, pyme_a):
    return crear_usuario(Rol.ADMIN, pyme_a, "otro-admin@prueba.mx")


@pytest.mark.parametrize("accion,estado", [("aprobar", "aprobado"), ("rechazar", "rechazado")])
def test_el_administrador_decide_y_queda_la_decision_y_la_bitacora(accion, estado, admin, cliente_de, crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    r = cliente_de(admin).post(url(b.pk, accion), {}, format="json")
    assert r.status_code == 200 and r.json()["estado"] == estado and r.json()["id"] == b.pk
    b.refresh_from_db()
    a = b.aprobacion
    assert b.estado == estado and (a.resultado, a.pyme, a.creado_por_tipo, a.creado_por) == (estado, pyme_a, "persona", str(admin.pk))
    [e] = Entrada.objects.de(pyme_a)
    assert (e.actor_tipo, e.usuario, e.referencia) == ("persona", admin, f"borrador:{b.pk}") and accion in e.accion



@pytest.mark.parametrize("accion", ["aprobar", "rechazar"])
@pytest.mark.parametrize("rol", MAL_ROLES, ids=lambda r: r.value)
def test_p_s07_los_demas_roles_reciben_403_y_no_cambia_nada(rol, accion, crear_usuario, cliente_de, crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    u = crear_usuario(rol, None if rol == Rol.OPERADOR_PLATAFORMA else pyme_a, "otro@prueba.mx")
    assert cliente_de(u).post(url(b.pk, accion), {}, format="json").status_code == 403
    assert sin_efectos(pyme_a, b)


@pytest.mark.parametrize("accion", ["aprobar", "rechazar"])
def test_p_s07_una_cuenta_de_servicio_no_decide_da_401_y_no_cambia_nada(accion, db, crear_borrador, pyme_a, maquina_a):
    """D-23: un token de servicio (SA-02, la que crea borradores) en un endpoint de usuario da 401; el efecto es el mismo: no se decide nada."""
    b = crear_borrador(pyme_a, maquina_a)
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer " + firmar("SA-02", scope="borradores:decidir", pyme=pyme_a.pk))
    assert c.post(url(b.pk, accion), {}, format="json").status_code == 401
    assert sin_efectos(pyme_a, b)


def test_sin_credenciales_es_401(db, crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    assert APIClient().post(url(b.pk, "aprobar"), {}, format="json").status_code == 401
    assert sin_efectos(pyme_a, b)


@pytest.mark.parametrize("primera,segunda", [("aprobar", "aprobar"), ("aprobar", "rechazar"), ("rechazar", "aprobar"), ("rechazar", "rechazar")])
def test_un_borrador_ya_decidido_da_409_y_no_se_escribe_nada_mas(primera, segunda, admin, otro_admin, cliente_de, crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    assert cliente_de(admin).post(url(b.pk, primera), {}, format="json").status_code == 200
    r = cliente_de(otro_admin).post(url(b.pk, segunda), {}, format="json")
    assert r.status_code == 409 and set(r.json()) == {"type", "title", "status", "detail"}
    assert Aprobacion.objects.de(pyme_a).count() == 1 and Entrada.objects.de(pyme_a).count() == 1    # solo la primera decisión


def test_un_borrador_de_otra_pyme_o_inexistente_da_404_y_no_se_toca(admin, cliente_de, crear_borrador, pyme_b, maquina_b):
    ajeno = crear_borrador(pyme_b, maquina_b)
    c = cliente_de(admin)
    assert c.post(url(ajeno.pk, "aprobar"), {}, format="json").status_code == 404
    assert c.post(url(999999, "aprobar"), {}, format="json").status_code == 404
    assert sin_efectos(pyme_b, ajeno)


@pytest.mark.parametrize("pk", ["abc", "1.5", "-1", "0"])
def test_un_identificador_que_no_es_un_entero_positivo_da_404_y_no_un_500(pk, admin, cliente_de, crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    assert cliente_de(admin).post(url(pk, "aprobar"), {}, format="json").status_code == 404
    assert sin_efectos(pyme_a, b)


def test_dt_37_un_fallo_al_escribir_la_bitacora_no_deja_nada_escrito(admin, cliente_de, crear_borrador, pyme_a, maquina_a, monkeypatch):
    def fallar(self, *a, **k):
        raise RuntimeError("fallo inyectado en la bitácora")
    b = crear_borrador(pyme_a, maquina_a)
    cliente = cliente_de(admin)                                     # iniciar sesión antes de romper la bitácora
    monkeypatch.setattr(Entrada, "save", fallar)
    assert cliente.post(url(b.pk, "aprobar"), {}, format="json").status_code == 500
    monkeypatch.undo()
    assert sin_efectos(pyme_a, b)                                  # ni el estado ni la decisión sobreviven


def test_la_respuesta_expone_solo_campos_explicitos_con_los_metadatos_del_adr_0016(admin, cliente_de, crear_borrador, pyme_a, maquina_a):
    """ADR 0016 (D-22): metadatos mínimos y claves enteras; nada de campos internos del modelo."""
    r = cliente_de(admin).post(url(crear_borrador(pyme_a, maquina_a).pk, "aprobar"), {}, format="json")
    datos = r.json()
    assert set(datos) == {"id", "maquina", "descripcion", "cantidad", "monto", "estado",
                          "pyme", "creado_por_tipo", "creado_por", "creado_en", "aprobacion"}
    assert all(isinstance(datos[k], int) for k in ("id", "maquina", "pyme"))          # claves enteras
    assert (datos["creado_por_tipo"], datos["creado_por"]) == ("cuenta_de_servicio", "SA-02")
    assert datos["creado_en"]


def test_la_aprobacion_anidada_lleva_su_procedencia(admin, cliente_de, crear_borrador, pyme_a, maquina_a):
    """La decisión es un registro de operación: quién la tomó y cuándo, no solo el resultado."""
    datos = cliente_de(admin).post(url(crear_borrador(pyme_a, maquina_a).pk, "aprobar"), {}, format="json").json()
    aprobacion = datos["aprobacion"]
    assert set(aprobacion) == {"id", "resultado", "pyme", "creado_por_tipo", "creado_por", "creado_en"}
    assert aprobacion["resultado"] == "aprobado"
    assert (aprobacion["creado_por_tipo"], aprobacion["creado_por"]) == ("persona", str(admin.pk))
    assert isinstance(aprobacion["id"], int) and isinstance(aprobacion["pyme"], int)


def test_sin_decision_la_aprobacion_es_nula_no_ausente(admin, cliente_de, crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    assert cliente_de(admin).get(f"/api/v1/borradores/{b.pk}/").json()["aprobacion"] is None


# --- Concurrencia (DT-38): conexiones reales, así que la prueba no puede ir dentro de la transacción de pytest ---------------------------------

@pytest.fixture
def permitir_vaciar_la_bitacora(transactional_db):
    """Las pruebas transaccionales vacían las tablas al terminar con TRUNCATE y la bitácora lo prohíbe con un disparador (P-S08). Solo durante esa limpieza
    se desactivan los disparadores de la sesión; `flush` emite `post_migrate` al acabar y ahí se restablece."""
    from django.db.models.signals import post_migrate

    def restablecer(sender=None, **kwargs):
        with connection.cursor() as c:
            c.execute("SET session_replication_role = DEFAULT")
        post_migrate.disconnect(restablecer)

    post_migrate.connect(restablecer, weak=False)
    yield
    with connection.cursor() as c:
        c.execute("SET session_replication_role = replica")


@pytest.mark.django_db(transaction=True)
def test_dos_aprobaciones_simultaneas_dan_un_200_y_un_409(permitir_vaciar_la_bitacora, admin, otro_admin, cliente_de, crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    cabeceras = [cliente_de(u)._credentials["HTTP_AUTHORIZATION"] for u in (admin, otro_admin)]    # los accesos se hacen antes de lanzar los hilos
    barrera, codigos = threading.Barrier(2), []

    def decidir(cabecera):
        try:
            c = APIClient()
            c.credentials(HTTP_AUTHORIZATION=cabecera)
            barrera.wait(10)
            codigos.append(c.post(url(b.pk, "aprobar"), {}, format="json").status_code)
        finally:
            connections.close_all()

    hilos = [threading.Thread(target=decidir, args=(h,)) for h in cabeceras]
    [h.start() for h in hilos]
    [h.join(30) for h in hilos]
    assert sorted(codigos) == [200, 409]
    assert Aprobacion.objects.de(pyme_a).count() == 1 and Entrada.objects.de(pyme_a).count() == 1


@pytest.mark.django_db(transaction=True)
def test_el_segundo_en_decidir_espera_el_bloqueo_de_la_fila(permitir_vaciar_la_bitacora, admin, otro_admin, crear_borrador, pyme_a, maquina_a, monkeypatch):
    """Demuestra el bloqueo, no solo el resultado: A retiene la fila a mitad de su transacción y B tiene que esperar a que A termine."""
    from aplicaciones.ordenes import casos_de_uso
    from aplicaciones.ordenes.estados import Decision, TransicionInvalida
    b = crear_borrador(pyme_a, maquina_a)
    original, dentro, liberar, ya_entro_alguien = casos_de_uso.decidir, threading.Event(), threading.Event(), []

    def decidir_lento(estado, decision):
        if not ya_entro_alguien:
            ya_entro_alguien.append(True)
            dentro.set()
            assert liberar.wait(10)
        return original(estado, decision)

    monkeypatch.setattr(casos_de_uso, "decidir", decidir_lento)
    resultados = {}

    def llamar(nombre, usuario):
        try:
            resultados[nombre] = casos_de_uso.decidir_borrador(pyme=pyme_a, borrador_id=b.pk, decision=Decision.APROBAR, usuario=usuario)
        except Exception as e:                    # noqa: BLE001 - se guarda para comprobarlo en el hilo principal
            resultados[nombre] = e
        finally:
            connections.close_all()

    a = threading.Thread(target=llamar, args=("A", admin))
    a.start()
    assert dentro.wait(10), "A no llegó a retener la fila"
    otro = threading.Thread(target=llamar, args=("B", otro_admin))
    otro.start()
    otro.join(0.8)
    assert otro.is_alive(), "B no esperó: no hay bloqueo de la fila"
    liberar.set()
    a.join(10)
    otro.join(10)
    assert isinstance(resultados["A"], Borrador) and isinstance(resultados["B"], TransicionInvalida)
    assert Aprobacion.objects.de(pyme_a).count() == 1 and Entrada.objects.de(pyme_a).count() == 1
