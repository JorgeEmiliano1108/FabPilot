"""La Alerta llega a la app con el nombre de su Máquina (UX-02), nunca solo con el identificador."""
from datetime import date
from decimal import Decimal

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta
from aplicaciones.componentes.models import FichaDeModelo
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


def test_la_primera_alerta_de_la_lista_es_la_mas_reciente(crear_usuario, cliente_de, pyme_a, maquina_a):
    """La app muestra la primera como «última»: con el orden contrario enseñaba la más vieja."""
    vieja, nueva = _alerta(pyme_a, maquina_a), _alerta(pyme_a, maquina_a)
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    assert [a["id"] for a in cliente.get("/api/v1/alertas/").json()["results"]] == [nueva.pk, vieja.pk]


def test_la_ficha_se_empareja_sin_distinguir_mayusculas(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a):
    for pyme, uso in ((pyme_a, "Propia"), (pyme_b, "Ajena")):
        FichaDeModelo.objects.create(pyme=pyme, marca="Haas", modelo="VF-2", uso_previsto=uso, fuente="Manual",
                                     url_oficial="https://ejemplo.mx", fecha_verificacion=date(2026, 1, 1), aprobado=True)
    maquina_a.marca, maquina_a.modelo = "HAAS", "vf-2"
    maquina_a.save()
    _alerta(pyme_a, maquina_a)
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    assert cliente.get("/api/v1/alertas/").json()["results"][0]["ficha"]["uso_previsto"] == "Propia"


def test_las_alertas_se_filtran_por_maquina(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a, maquina_b):
    otra = Maquina.objects.create(pyme=pyme_a, nombre="Prensa 02", numero_serie="S-2", umbral=Decimal("0.70"))
    propia = _alerta(pyme_a, maquina_a)
    _alerta(pyme_a, otra)
    _alerta(pyme_b, maquina_b)
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    def ids(maquina_id):
        return [a["id"] for a in cliente.get("/api/v1/alertas/", {"maquina_id": maquina_id}).json()["results"]]

    assert ids(maquina_a.pk) == [propia.pk]
    assert ids(maquina_b.pk) == [], "la máquina de otra PYME no revela sus alertas"
