"""La Alerta llega a la app con el nombre de su Máquina (UX-02), nunca solo con el identificador."""
from decimal import Decimal

from aplicaciones.alertas.models import Alerta
from nucleo_comun.roles import Rol


def _alerta(pyme, maquina):
    return Alerta.objects.create(pyme=pyme, maquina=maquina, puntaje=Decimal("0.85"), umbral=Decimal("0.70"))


def test_la_lista_de_alertas_incluye_el_nombre_de_la_maquina(crear_usuario, cliente_de, pyme_a, maquina_a):
    alerta = _alerta(pyme_a, maquina_a)
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    respuesta = cliente.get("/api/v1/alertas/")

    assert respuesta.status_code == 200
    fila = next(a for a in respuesta.json()["results"] if a["id"] == alerta.pk)
    assert fila["maquina"] == maquina_a.pk
    assert fila["maquina_nombre"] == "Torno CNC 03"


def test_una_alerta_ajena_no_revela_el_nombre_de_su_maquina(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_b):
    alerta_ajena = _alerta(pyme_b, maquina_b)
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    assert cliente.get(f"/api/v1/alertas/{alerta_ajena.pk}/").status_code == 404
    assert all(a["id"] != alerta_ajena.pk for a in cliente.get("/api/v1/alertas/").json()["results"])
