"""RF-20: la Bitácora técnica se escribe por Máquina; el Técnico lee la de una máquina o la auditoría entera."""
import time

from aplicaciones.activos.models import Maquina
from aplicaciones.bitacora.models import Entrada
from nucleo_comun.roles import Rol

URL = "/api/v1/bitacora/"


def _otra_maquina(pyme):
    return Maquina.objects.create(pyme=pyme, nombre="Prensa hidráulica 02", umbral="0.60")


def test_el_post_publico_exige_maquina(crear_usuario, cliente_de, pyme_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    r = tecnico.post(URL, {"accion": "Nota sin máquina"}, format="json")

    assert r.status_code == 400
    assert "maquina" in r.json()["campos"]


def test_el_post_publico_es_una_nota_tecnica_de_la_maquina(crear_usuario, cliente_de, pyme_a, maquina_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    r = tecnico.post(URL, {"maquina": maquina_a.pk, "accion": "Revisión de husillo"}, format="json")

    assert r.status_code == 201, r.content
    entrada = Entrada.objects.de(pyme_a).get()
    assert entrada.tipo == "nota_tecnica"
    assert entrada.maquina == maquina_a
    assert entrada.usuario is not None and entrada.actor_tipo == "persona"


def test_la_nota_admite_500_caracteres_y_rechaza_501(crear_usuario, cliente_de, pyme_a, maquina_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    assert tecnico.post(URL, {"maquina": maquina_a.pk, "accion": "x" * 500}, format="json").status_code == 201
    assert tecnico.post(URL, {"maquina": maquina_a.pk, "accion": "x" * 501}, format="json").status_code == 400


def test_no_se_puede_escribir_en_una_maquina_de_otra_pyme(crear_usuario, cliente_de, pyme_a, maquina_b):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    r = tecnico.post(URL, {"maquina": maquina_b.pk, "accion": "Máquina ajena"}, format="json")

    assert r.status_code == 400
    assert not Entrada.objects.de(pyme_a).exists()


def test_la_bitacora_se_filtra_por_la_maquina_elegida(crear_usuario, cliente_de, pyme_a, maquina_a, maquina_b):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    otra = _otra_maquina(pyme_a)
    for maquina, texto in ((maquina_a, "Nota del torno"), (otra, "Nota de la prensa")):
        assert tecnico.post(URL, {"maquina": maquina.pk, "accion": texto}, format="json").status_code == 201

    assert len(tecnico.get(URL).json()["results"]) == 2
    r = tecnico.get(URL, {"maquina": maquina_a.pk})
    assert r.status_code == 200
    assert [e["accion"] for e in r.json()["results"]] == ["Nota del torno"]
    assert tecnico.get(URL, {"maquina": maquina_b.pk}).status_code == 404


def test_r01_lee_la_auditoria_con_actor_tipo_y_maquina(crear_usuario, cliente_de, pyme_a, maquina_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="tec-auditoria@prueba.mx"))
    admin = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="admin-auditoria@prueba.mx"))
    assert tecnico.post(URL, {"maquina": maquina_a.pk, "accion": "Cambio de correa"}, format="json").status_code == 201

    entrada = admin.get(URL).json()["results"][0]

    assert entrada["tipo"] == "nota_tecnica"
    assert entrada["maquina"] == maquina_a.pk
    assert entrada["maquina_nombre"] == "Torno CNC 03"
    assert entrada["actor_tipo"] == "persona"
    assert entrada["actor_nombre"] == "Usuario R-04"
    assert "tec-auditoria@prueba.mx" not in str(entrada)


def test_r05_no_entra_a_la_bitacora_de_negocio(crear_usuario, cliente_de, pyme_a, maquina_a):
    administrador = cliente_de(crear_usuario(Rol.ADMINISTRADOR, None))

    assert administrador.get(URL).status_code == 403
    assert administrador.post(URL, {"maquina": maquina_a.pk, "accion": "No permitido"}, format="json").status_code == 403


def test_la_nota_del_informe_ignora_un_cierre_de_paro_posterior(crear_usuario, cliente_de, pyme_a, maquina_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert tecnico.post(URL, {"maquina": maquina_a.pk, "accion": "Revisión del husillo"},
                        format="json").status_code == 201
    paro = tecnico.post("/api/v1/paros/", {
        "maquina": maquina_a.pk, "inicio": "2026-11-30T08:00:00Z", "fin": None,
        "tipo": "no_planificado", "causa": "Falla posterior a la nota",
    }, format="json")
    assert paro.status_code == 201
    time.sleep(0.01)
    assert tecnico.patch(f"/api/v1/paros/{paro.json()['id']}/cerrar/",
                         {"fin": "2026-11-30T09:00:00Z"}, format="json").status_code == 200

    contenido = tecnico.get("/api/v1/informes/tecnico/", {"maquina_id": maquina_a.pk}).content.decode()
    nota = contenido.split("## Nota técnica del técnico", 1)[1].split("\n## ", 1)[0]

    assert "Revisión del husillo" in nota
    assert "Cerró el paro" not in nota
