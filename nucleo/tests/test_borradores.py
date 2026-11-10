"""S3 / PL-12 / RF-09 / RF-02 / DT-18: `Borrador` y `Aprobacion`. Las reglas viven en la base (restricciones), no solo en el ORM: cada prueba
de integridad escribe también con SQL directo, que es lo que haría un código que se salte el ORM (DT-37, DT-38)."""
from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.models import ProtectedError

from aplicaciones.ordenes.models import Aprobacion, Borrador
from nucleo_comun.pyme import ConsultaSinPyme, PymeManager


def aprobacion_de(borrador, **extra):
    datos = dict(borrador=borrador, pyme=borrador.pyme, resultado="aprobado", creado_por_tipo="persona", creado_por="1") | extra
    return Aprobacion.objects.create(**datos)


def test_un_borrador_nuevo_queda_pendiente_y_con_los_metadatos_del_adr_0016(crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    b.refresh_from_db()
    assert b.estado == "pendiente" and b.creado_en is not None
    assert (b.creado_por_tipo, b.creado_por, b.pyme) == ("cuenta_de_servicio", "SA-02", pyme_a)
    assert isinstance(b.pk, int)                      # ADR 0016: clave entera; los UUID son solo para registros nacidos en el dispositivo


@pytest.mark.parametrize("cambio", [
    {"estado": "anulado"}, {"cantidad": 0}, {"monto": Decimal("-1.00")}, {"creado_por_tipo": "robot"},
], ids=["estado", "cantidad_cero", "monto_negativo", "tipo_de_creador"])
def test_la_base_rechaza_un_borrador_que_viola_una_restriccion(cambio, crear_borrador, pyme_a, maquina_a):
    with pytest.raises(IntegrityError), transaction.atomic():
        crear_borrador(pyme_a, maquina_a, **cambio)


def test_la_base_rechaza_un_estado_invalido_aunque_se_escriba_sin_el_orm(crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    with pytest.raises(IntegrityError), transaction.atomic(), connection.cursor() as c:
        c.execute("UPDATE ordenes_borrador SET estado = 'anulado' WHERE id = %s", [b.pk])


def test_solo_hay_una_decision_por_borrador(crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    aprobacion_de(b)
    with pytest.raises(IntegrityError), transaction.atomic():
        aprobacion_de(b, resultado="rechazado")


def test_la_base_rechaza_una_segunda_decision_aunque_se_escriba_sin_el_orm(crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    aprobacion_de(b)
    with pytest.raises(IntegrityError), transaction.atomic(), connection.cursor() as c:
        c.execute("INSERT INTO ordenes_aprobacion (borrador_id, pyme_id, resultado, creado_por_tipo, creado_por, creado_en) "
                  "VALUES (%s, %s, 'rechazado', 'persona', '1', now())", [b.pk, pyme_a.pk])


@pytest.mark.parametrize("cambio", [{"resultado": "pendiente"}, {"creado_por_tipo": "robot"}], ids=["resultado", "tipo_de_creador"])
def test_la_base_rechaza_una_decision_que_viola_una_restriccion(cambio, crear_borrador, pyme_a, maquina_a):
    with pytest.raises(IntegrityError), transaction.atomic():
        aprobacion_de(crear_borrador(pyme_a, maquina_a), **cambio)


def test_p_s02_un_borrador_solo_se_ve_desde_su_pyme(crear_borrador, pyme_a, pyme_b, maquina_a, maquina_b):
    b_a, b_b = crear_borrador(pyme_a, maquina_a), crear_borrador(pyme_b, maquina_b)
    assert list(Borrador.objects.de(pyme_a)) == [b_a]
    assert not Borrador.objects.de(pyme_a).filter(pk=b_b.pk).exists()       # el 404 de la API (S4) sale de aquí
    aprobacion_de(b_a)
    assert Aprobacion.objects.de(pyme_a).count() == 1 and Aprobacion.objects.de(pyme_b).count() == 0


def test_no_se_puede_consultar_un_borrador_sin_indicar_la_pyme(crear_borrador, pyme_a, maquina_a):
    crear_borrador(pyme_a, maquina_a)
    for modelo in (Borrador, Aprobacion):
        assert isinstance(modelo.objects, PymeManager)
        with pytest.raises(ConsultaSinPyme):
            list(modelo.objects.all())


def test_no_se_borra_lo_que_tiene_borradores_ni_un_borrador_ya_decidido(crear_borrador, pyme_a, maquina_a):
    b = crear_borrador(pyme_a, maquina_a)
    aprobacion_de(b)
    for objeto in (b, maquina_a, pyme_a):
        with pytest.raises(ProtectedError), transaction.atomic():
            objeto.delete()
