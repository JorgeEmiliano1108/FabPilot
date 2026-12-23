"""RF-02: aislamiento por PYME. P-S02 (BOLA): acceso cruzado devuelve 404."""
import pytest
from django.apps import apps

from aplicaciones.activos.models import Maquina
from nucleo_comun.pyme import ConsultaSinPyme, PymeManager
from nucleo_comun.roles import Rol


def test_consulta_sin_pyme_es_imposible(maquina_a):
    with pytest.raises(ConsultaSinPyme):
        list(Maquina.objects.all())
    with pytest.raises(ConsultaSinPyme):
        Maquina.objects.count()
    with pytest.raises(ConsultaSinPyme):
        Maquina.objects.filter(nombre="Torno CNC 03").exists()
    with pytest.raises(ConsultaSinPyme):
        Maquina.objects.get(pk=maquina_a.pk)


def test_de_pyme_solo_devuelve_las_suyas(maquina_a, maquina_b, pyme_a):
    assert list(Maquina.objects.de(pyme_a)) == [maquina_a]
    assert Maquina.objects.de(pyme_a).filter(nombre="Torno ajeno").count() == 0


def test_de_none_se_rechaza():
    with pytest.raises(ConsultaSinPyme):
        Maquina.objects.de(None)


def test_todo_modelo_con_pyme_usa_el_gestor_obligatorio(db):
    for app in ("activos", "componentes", "alertas", "paros", "bitacora", "ordenes"):
        for modelo in apps.get_app_config(app).get_models():
            assert isinstance(modelo.objects, PymeManager), modelo


def test_lista_solo_maquinas_de_mi_pyme(crear_usuario, cliente_de, pyme_a, maquina_a, maquina_b):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.get("/api/v1/maquinas/")
    assert r.status_code == 200
    assert [m["nombre"] for m in r.json()["results"]] == ["Torno CNC 03"]


def test_maquina_de_otra_pyme_devuelve_404(crear_usuario, cliente_de, pyme_a, maquina_b):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert cliente.get(f"/api/v1/maquinas/{maquina_b.pk}/").status_code == 404
