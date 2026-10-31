"""RF-11 / P-S08: la bitácora rechaza UPDATE y DELETE, en el ORM y en la base de datos."""
import pytest
from django.db import DatabaseError, connection, transaction

from aplicaciones.bitacora.models import Entrada, InmutableError


@pytest.fixture
def entrada(pyme_a):
    return Entrada.objects.create(pyme=pyme_a, actor_tipo="agente", cuenta_servicio="SA-02", accion="T-05 crear_borrador_orden", traza_id="t-1")


def test_inserta_entradas(entrada, pyme_a):
    assert Entrada.objects.de(pyme_a).count() == 1


def test_el_orm_no_modifica_ni_borra(entrada):
    entrada.accion = "otra"
    with pytest.raises(InmutableError):
        entrada.save()
    with pytest.raises(InmutableError):
        entrada.delete()


@pytest.mark.parametrize("sql", [
    "UPDATE bitacora_entrada SET accion = 'x'",
    "DELETE FROM bitacora_entrada",
    "SET CONSTRAINTS ALL IMMEDIATE; TRUNCATE bitacora_entrada",
])
def test_la_base_rechaza_update_delete_y_truncate(entrada, sql):
    """Incluso con permisos de dueño: lo impide un disparador (defensa en profundidad)."""
    with pytest.raises(DatabaseError, match="solo inserción"):
        with transaction.atomic(), connection.cursor() as c:
            c.execute(sql)
