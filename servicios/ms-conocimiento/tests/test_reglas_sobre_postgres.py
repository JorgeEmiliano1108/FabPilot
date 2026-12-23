"""DT-124 · Lo que C-10 promete sobre sus datos, contra PostgreSQL con pgvector y el esquema de producción.

`pruebas/ejecutar_servicio.sh ms-conocimiento` levanta la base; sin ella estas pruebas no pueden decir nada y se omiten.
"""
import os
from datetime import date

import pytest

from ms_conocimiento.adaptadores.salida import repositorio

pytestmark = pytest.mark.skipif(not os.environ.get("DB_HOST"), reason="sin PostgreSQL: usa pruebas/ejecutar_servicio.sh")


@pytest.fixture(autouse=True)
def base_vacia():
    with repositorio._conectar() as conexion:
        conexion.execute("TRUNCATE conocimiento.fragmento_de_conocimiento, conocimiento.documento_de_conocimiento")


def registrar(pyme_id=1, huella="h1", markdown="Cambiar aceite cada 500 horas.", url="https://e.mx/m.pdf"):
    return repositorio.registrar_manual(pyme_id=pyme_id, marca="Haas", modelo="VF-2", fuente="Manual Haas", url=url,
                                        hash_contenido=huella, markdown=markdown)


def buscar(consulta="aceite", pyme_id=1):
    return repositorio.buscar(pyme_id=pyme_id, marca="Haas", modelo="VF-2", consulta=consulta)


def test_un_manual_sin_aprobar_no_se_puede_buscar():
    registrar()
    assert buscar() == []
    assert repositorio.listar(pyme_id=1)[0]["aprobado"] is False


def test_al_aprobarlo_se_cita_con_su_fuente_y_al_rechazarlo_desaparece():
    documento = registrar()
    assert repositorio.aprobar(pyme_id=1, documento_id=documento) is True
    [fragmento] = buscar()
    assert (fragmento["documento_id"], fragmento["fuente"], fragmento["pagina"]) == (documento, "Manual Haas", 1)
    assert repositorio.rechazar(pyme_id=1, documento_id=documento) is True
    assert buscar() == []


def test_aprobar_una_version_nueva_retira_la_anterior():
    anterior = registrar()
    repositorio.aprobar(pyme_id=1, documento_id=anterior)
    nueva = registrar(huella="h2", markdown="Cambiar aceite cada 1000 horas.")
    assert nueva != anterior
    assert [f["documento_id"] for f in buscar()] == [anterior]
    repositorio.aprobar(pyme_id=1, documento_id=nueva)
    assert [f["documento_id"] for f in buscar()] == [nueva]


def test_otra_pyme_no_ve_ni_aprueba():
    documento = registrar()
    assert repositorio.aprobar(pyme_id=2, documento_id=documento) is False
    assert repositorio.obtener(pyme_id=2, documento_id=documento) is None
    assert repositorio.listar(pyme_id=2) == []
    repositorio.aprobar(pyme_id=1, documento_id=documento)
    assert buscar(pyme_id=2) == []


def test_la_busqueda_cita_la_pagina_del_marcador():
    documento = registrar(markdown="<!-- pagina: 1 -->\nCambiar aceite.\n\n<!-- pagina: 14 -->\nRevisar el filtro.\n")
    repositorio.aprobar(pyme_id=1, documento_id=documento)
    assert [f["pagina"] for f in buscar("filtro")] == [14]


def test_aprobar_fecha_la_verificacion_para_poder_citarla():
    """La cita que recibe el Asistente lleva texto en `fecha_verificacion` (ms-agentes rechaza un nulo)."""
    documento = registrar()
    repositorio.aprobar(pyme_id=1, documento_id=documento)
    [fragmento] = buscar()
    assert fragmento["fecha_verificacion"] == date.today().isoformat()
