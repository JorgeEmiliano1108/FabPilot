"""RF-05 / RF-11 / A09: un cierre sin Bitácora es una acción sin registrar; no puede quedar a medias."""
from aplicaciones.bitacora.models import Entrada
from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol


def test_si_falla_la_bitacora_el_cierre_no_queda_registrado(monkeypatch, crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="atomico@prueba.mx"))
    creado = cliente.post("/api/v1/paros/", {
        "maquina": maquina_a.pk, "inicio": "2026-11-30T08:00:00Z", "fin": None,
        "tipo": "no_planificado", "causa": "Falla para cerrar",
    }, format="json")
    paro_id = creado.json()["id"]

    def fallar(*args, **kwargs):
        raise RuntimeError("la bitácora no responde")

    monkeypatch.setattr(Entrada.objects, "create", fallar)
    respuesta = cliente.patch(f"/api/v1/paros/{paro_id}/cerrar/", {"fin": "2026-11-30T09:30:00Z"}, format="json")

    assert respuesta.status_code == 500
    assert Paro.objects.de(pyme_a).get(pk=paro_id).fin is None
