"""P-U07 y P-I05 · RF-13 / Matriz §3.3 (WP-08): sincronización por lote con UUID idempotente, dos tiempos y reglas de conflicto."""
from datetime import timedelta
from uuid import UUID

from django.utils import timezone

from aplicaciones.bitacora.models import Entrada
from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol

URL = "/api/v1/paros/sincronizar/"


def paro(uuid, maquina_id, *, captured=None, fin=None, tipo="no_planificado", causa="Ruido"):
    ahora = timezone.now().replace(microsecond=0)
    return {
        "uuid_cliente": uuid,
        "maquina_id": maquina_id,
        "inicio": (ahora - timedelta(hours=1)).isoformat(),
        "fin": fin,
        "tipo": tipo,
        "causa": causa,
        "captured_at": (captured or ahora - timedelta(minutes=1)).isoformat(),
    }


def cliente_tecnico(crear_usuario, cliente_de, pyme_a):
    return cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="sync@prueba.mx"))


def test_lote_crea_los_paros_y_conserva_captured_at(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    cuerpo = paro("11111111-1111-4111-8111-111111111111", maquina_a.pk)

    r = cliente.post(URL, {"paros": [cuerpo]}, format="json")

    assert r.status_code == 200, r.content
    [resultado] = r.json()["resultados"]
    assert resultado["estado"] == "creado" and resultado["uuid_cliente"] == cuerpo["uuid_cliente"]
    guardado = Paro.objects.de(pyme_a).get(uuid_cliente=cuerpo["uuid_cliente"])
    assert guardado.captured_at.isoformat() == cuerpo["captured_at"]
    assert guardado.received_at is not None and guardado.registrado_por.rol == Rol.TECNICO


def test_reenviar_el_mismo_lote_no_duplica(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    cuerpo = paro("22222222-2222-4222-8222-222222222222", maquina_a.pk)

    assert cliente.post(URL, {"paros": [cuerpo]}, format="json").status_code == 200
    segunda = cliente.post(URL, {"paros": [cuerpo]}, format="json")

    assert segunda.json()["resultados"][0]["estado"] == "duplicado"
    assert Paro.objects.de(pyme_a).count() == 1


def test_maquina_ajena_no_se_escribe_y_se_devuelve_error(crear_usuario, cliente_de, pyme_a, maquina_b):
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    cuerpo = paro("33333333-3333-4333-8333-333333333333", maquina_b.pk)

    r = cliente.post(URL, {"paros": [cuerpo]}, format="json")

    assert r.status_code == 200
    assert r.json()["resultados"][0]["estado"] == "error"
    assert Paro.objects.de(pyme_a).count() == 0


def sincronizar(cliente, cuerpo, *, reloj=timedelta(0)):
    """`reloj` es cuánto se desvía el reloj del dispositivo en el momento de ENVIAR."""
    return cliente.post(URL, {"paros": [cuerpo], "enviado_en": (timezone.now() + reloj).isoformat()}, format="json")


def test_un_paro_que_espero_horas_en_la_cola_se_guarda_sin_marca(crear_usuario, cliente_de, pyme_a, maquina_a):
    """DT-121: la espera sin conexión no es un desfase de reloj."""
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    cuerpo = paro("44444444-4444-4444-8444-444444444444", maquina_a.pk, captured=timezone.now() - timedelta(hours=8))

    [resultado] = sincronizar(cliente, cuerpo).json()["resultados"]

    assert resultado["estado"] == "creado"
    assert Paro.objects.de(pyme_a).get().requiere_revision is False


def test_un_reloj_desfasado_guarda_el_paro_marcado_para_revision(crear_usuario, cliente_de, pyme_a, maquina_a):
    """Matriz §3.3: el registro se marca y el Administrador lo revisa antes de que entre al análisis."""
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    cuerpo = paro("45454545-4545-4454-8454-454545454545", maquina_a.pk)

    [resultado] = sincronizar(cliente, cuerpo, reloj=-timedelta(minutes=20)).json()["resultados"]

    assert resultado["estado"] == "creado"
    assert Paro.objects.de(pyme_a).get().requiere_revision is True


def test_cierre_doble_registra_la_discrepancia_en_bitacora_y_prevalece_el_servidor(
    crear_usuario, cliente_de, pyme_a, maquina_a
):
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    uuid = "55555555-5555-4555-8555-555555555555"
    fin = (timezone.now() - timedelta(minutes=5)).isoformat()
    cuerpo = paro(uuid, maquina_a.pk, fin=fin)
    cliente.post(URL, {"paros": [cuerpo]}, format="json")
    original = Paro.objects.de(pyme_a).get(uuid_cliente=uuid)

    otro_fin = (timezone.now() - timedelta(minutes=2)).isoformat()
    otro = paro(uuid, maquina_a.pk, fin=otro_fin)
    r = cliente.post(URL, {"paros": [otro]}, format="json")

    assert r.json()["resultados"][0]["estado"] == "duplicado"
    assert Paro.objects.de(pyme_a).get(pk=original.pk).fin == original.fin
    assert Entrada.objects.de(pyme_a).filter(referencia=f"paro:{original.pk}", accion__contains="sincronizacion").exists()


def test_datos_invalidos_se_rechazan_antes_de_escribir(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    malo = paro("66666666-6666-4666-8666-666666666666", maquina_a.pk, causa="x" * 201)

    r = cliente.post(URL, {"paros": [malo]}, format="json")

    assert r.status_code == 422
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]
    assert "paros.causa" in r.json()["campos"]
    assert Paro.objects.de(pyme_a).count() == 0


def test_un_lote_mayor_a_cien_se_rechaza(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    lote = [paro(f"77777777-7777-4777-8777-{i:012d}", maquina_a.pk) for i in range(101)]

    r = cliente.post(URL, {"paros": lote}, format="json")

    assert r.status_code == 422
    assert Paro.objects.de(pyme_a).count() == 0


def test_el_administrador_no_puede_sincronizar(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a, email="sync-admin@prueba.mx"))
    cuerpo = paro("88888888-8888-4888-8888-888888888888", maquina_a.pk)

    r = cliente.post(URL, {"paros": [cuerpo]}, format="json")

    assert r.status_code == 403
    assert Paro.objects.de(pyme_a).count() == 0


def test_una_falla_a_mitad_del_lote_no_deja_un_paro_a_medias_y_el_reintento_converge(
        crear_usuario, cliente_de, pyme_a, maquina_a, monkeypatch):
    """DT-37: cada paro es atómico y el lote es idempotente por UUID, no «todo o nada».

    La falla se inyecta DESPUÉS del INSERT del segundo paro: si no hubiera transacción, la fila
    quedaría escrita. Los paros ya confirmados se conservan y el reintento del mismo lote los
    reconoce como duplicados y solo crea el que faltaba.
    """
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    cliente.raise_request_exception = False
    uuids = [f"99999999-9999-4999-8999-{i:012d}" for i in range(3)]
    lote = {"paros": [paro(u, maquina_a.pk) for u in uuids]}

    guardar = Paro.save
    llamadas = []

    def guardar_con_falla(self, *args, **kwargs):
        guardar(self, *args, **kwargs)
        llamadas.append(self.uuid_cliente)
        if len(llamadas) == 2:
            raise RuntimeError("falla inyectada tras el INSERT")

    monkeypatch.setattr(Paro, "save", guardar_con_falla)
    assert cliente.post(URL, lote, format="json").status_code == 500
    monkeypatch.undo()

    assert set(Paro.objects.de(pyme_a).values_list("uuid_cliente", flat=True)) == {
        UUID(uuids[0])}, "solo el primero quedó confirmado; el segundo se revirtió entero"

    r = cliente.post(URL, lote, format="json")

    assert r.status_code == 200, r.content
    assert [x["estado"] for x in r.json()["resultados"]] == ["duplicado", "creado", "creado"]
    assert Paro.objects.de(pyme_a).count() == 3


def test_un_cuerpo_que_no_es_un_objeto_es_422_en_el_alta_de_un_paro(crear_usuario, cliente_de, pyme_a):
    """El alta de un paro espera un objeto JSON; una lista no puede romper la lectura de `uuid_cliente` con un 500."""
    cliente = cliente_tecnico(crear_usuario, cliente_de, pyme_a)
    cliente.raise_request_exception = False

    r = cliente.post("/api/v1/paros/", [], format="json")

    assert r.status_code in (400, 422), r.content
