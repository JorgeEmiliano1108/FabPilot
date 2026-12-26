"""Las listas cuestan las mismas consultas con pocas filas que con muchas (sin N+1)."""
from datetime import date
from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from aplicaciones.componentes.models import FichaDeModelo
from nucleo_comun.roles import Rol


def _maquina_con_alerta(pyme, n):
    marca = f"Marca {n}"
    FichaDeModelo.objects.create(pyme=pyme, marca=marca, modelo="X", fuente="Manual", url_oficial="https://ejemplo.mx",
                                 fecha_verificacion=date(2026, 1, 1), aprobado=True)
    maquina = Maquina.objects.create(pyme=pyme, nombre=f"Máquina {n}", numero_serie=f"S-{n}", marca=marca.upper(), modelo="x",
                                     umbral=Decimal("0.70"))
    alerta = Alerta.objects.create(pyme=pyme, maquina=maquina, puntaje=Decimal("0.80"), umbral=Decimal("0.70"))
    diagnostico = Diagnostico.objects.create(pyme=pyme, alerta=alerta, causa_probable="Desgaste")
    for i in range(2):
        Evidencia.objects.create(pyme=pyme, diagnostico=diagnostico, tipo="lectura", referencia=f"L-{n}{i}")


@pytest.mark.parametrize("ruta", ["/api/v1/alertas/", "/api/v1/diagnosticos/", "/api/v1/maquinas/panel/"])
def test_las_consultas_no_crecen_con_las_filas(ruta, crear_usuario, cliente_de, pyme_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    def consultas():
        with CaptureQueriesContext(connection) as captura:
            assert cliente.get(ruta).status_code == 200
        return len(captura)

    _maquina_con_alerta(pyme_a, 1)
    con_una = consultas()
    for n in range(2, 7):
        _maquina_con_alerta(pyme_a, n)

    assert 0 < con_una == consultas()
