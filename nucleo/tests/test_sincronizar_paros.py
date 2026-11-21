"""F-3 / DT-16b / RF-13 [propuesto] / P-I05: sincronización idempotente de paros.

Identificador del dispositivo (UUID), dos tiempos (captured_at/received_at), BOLA por máquina y marca de reloj desfasado (Matriz §3.3).
"""
import uuid
from datetime import timedelta

from django.utils import timezone

from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol

URL = "/api/v1/paros/sincronizar/"


def paro(maquina, *, id_cliente=None, fin="2h", capturado=None):
    ahora = timezone.now()
    return {
        "uuid_cliente": str(id_cliente or uuid.uuid4()),
        "maquina_id": maquina.pk,
        "inicio": (ahora - timedelta(hours=4)).isoformat(),
        "fin": (ahora - timedelta(hours=2)).isoformat(),
        "tipo": "no_planificado",
        "causa": "Falla del husillo",
        "captured_at": (capturado or ahora - timedelta(hours=3)).isoformat(),
    }


def test_reenviar_el_mismo_lote_no_duplica(crear_usuario, cliente_de, pyme_a, maquina_a):
    c = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    lote = {"paros": [paro(maquina_a, id_cliente=uuid.uuid4())]}
    assert c.post(URL, lote, format="json").json() == {"creados": 1, "ya_existentes": 0, "rechazados": []}
    assert c.post(URL, lote, format="json").json() == {"creados": 0, "ya_existentes": 1, "rechazados": []}
    assert Paro.objects.sin_filtro_de_pyme().count() == 1


def test_un_lote_con_varios_paros_guarda_los_dos_tiempos(crear_usuario, cliente_de, pyme_a, maquina_a):
    c = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    item = paro(maquina_a)
    assert c.post(URL, {"paros": [item]}, format="json").status_code == 201
    p = Paro.objects.sin_filtro_de_pyme().get()
    assert p.uuid_cliente == uuid.UUID(item["uuid_cliente"])
    assert p.captured_at is not None and p.received_at is not None
    assert p.registrado_por.rol == Rol.TECNICO
    assert p.pyme == pyme_a


def test_una_maquina_de_otra_pyme_se_rechaza_y_no_crea_nada(crear_usuario, cliente_de, pyme_a, maquina_b):
    c = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = c.post(URL, {"paros": [paro(maquina_b)]}, format="json")
    assert r.status_code == 201
    assert len(r.json()["rechazados"]) == 1
    assert r.json()["creados"] == 0
    assert not Paro.objects.sin_filtro_de_pyme().exists()


def test_un_reloj_muy_desfasado_se_marca(crear_usuario, cliente_de, pyme_a, maquina_a):
    c = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    antiguo = timezone.now() - timedelta(days=2)
    item = paro(maquina_a, capturado=antiguo)
    assert c.post(URL, {"paros": [item]}, format="json").status_code == 201
    assert Paro.objects.sin_filtro_de_pyme().get().reloj_desfasado is True


def test_un_reloj_correcto_no_se_marca(crear_usuario, cliente_de, pyme_a, maquina_a):
    c = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    item = paro(maquina_a, capturado=timezone.now())        # reloj sin desfase contra el servidor
    assert c.post(URL, {"paros": [item]}, format="json").status_code == 201
    assert Paro.objects.sin_filtro_de_pyme().get().reloj_desfasado is False


def test_un_uuid_repetido_dentro_del_mismo_lote_no_duplica(crear_usuario, cliente_de, pyme_a, maquina_a):
    c = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    ident = uuid.uuid4()
    r = c.post(URL, {"paros": [paro(maquina_a, id_cliente=ident), paro(maquina_a, id_cliente=ident)]}, format="json")
    assert r.status_code == 201
    assert Paro.objects.sin_filtro_de_pyme().count() == 1
