"""RF-03, RF-06, RF-07, RF-08, RF-15, RF-23 (alcance final del MVP, 30-nov).

Pruebas de comportamiento a través del ORM y del manager obligatorio por PYME.
Cada modelo con datos de negocio debe pertenecer a una PYME y no mezclarla con otra.
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from aplicaciones.componentes.models import Componente, Repuesto
from nucleo_comun.pyme import ConsultaSinPyme


def test_maquina_guarda_metadatos_de_la_ficha(pyme_a):
    maquina = Maquina.objects.create(
        pyme=pyme_a, nombre="Torno CNC 03", umbral=Decimal("0.70"),
        numero_serie="CNC-03-2024-001", marca="Haas", modelo="VF-2",
        fecha_compra=date(2024, 3, 15),
    )
    assert maquina.numero_serie == "CNC-03-2024-001"
    assert (maquina.marca, maquina.modelo) == ("Haas", "VF-2")
    assert maquina.fecha_compra == date(2024, 3, 15)


def test_numero_serie_es_unico_solo_dentro_de_la_pyme(pyme_a, pyme_b):
    Maquina.objects.create(pyme=pyme_a, nombre="A", umbral=Decimal("0.5"), numero_serie="SER-1")
    with transaction.atomic():
        with pytest.raises(IntegrityError):
            Maquina.objects.create(pyme=pyme_a, nombre="B", umbral=Decimal("0.5"), numero_serie="SER-1")
    # En otra PYME el mismo número de serie es legítimo: el aislamiento es la frontera.
    Maquina.objects.create(pyme=pyme_b, nombre="C", umbral=Decimal("0.5"), numero_serie="SER-1")
    assert Maquina.objects.de(pyme_b).count() == 1


def test_fecha_compra_no_puede_ser_futura(pyme_a):
    maquina = Maquina(
        pyme=pyme_a, nombre="Futura", umbral=Decimal("0.5"),
        fecha_compra=timezone.localdate() + timedelta(days=1),
    )
    with pytest.raises(ValidationError) as error:
        maquina.clean()
    assert "fecha_compra" in error.value.message_dict


def test_componentes_y_repuestos_son_por_pyme_y_estan_activos(pyme_a, pyme_b):
    componente = Componente.objects.create(pyme=pyme_a, nombre="Husillo", tipo="mecanico")
    repuesto = Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento 6205-2RS", precio=Decimal("1250.00"))
    assert list(Componente.objects.de(pyme_a)) == [componente]
    assert list(Repuesto.objects.de(pyme_a)) == [repuesto]
    assert componente.activo and repuesto.activo
    with pytest.raises(ConsultaSinPyme):
        list(Componente.objects.all())


def test_ficha_semilla_requiere_aprobacion_humana(pyme_a):
    componente = Componente.objects.create(
        pyme=pyme_a, nombre="Rodamiento", tipo="mecanico",
        fuente="Catálogo del fabricante", url_oficial="https://ejemplo.mx/ficha",
        fecha_verificacion=date(2026, 11, 23), aprobado=False,
    )
    assert componente.aprobado is False
    assert componente.aprobado_por is None


def test_alerta_tiene_un_diagnostico_y_cita_evidencia(pyme_a, maquina_a):
    alerta = Alerta.objects.create(
        pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.82"), umbral=Decimal("0.70"),
    )
    diagnostico = Diagnostico.objects.create(
        pyme=pyme_a, alerta=alerta, estado="completo",
        causa_probable="Desgaste en husillo", traza_id="a" * 32,
    )
    evidencia = Evidencia.objects.create(
        pyme=pyme_a, diagnostico=diagnostico, tipo="lectura", referencia="L-20481",
    )
    assert list(Alerta.objects.de(pyme_a)) == [alerta]
    assert diagnostico.alerta == alerta
    assert list(Evidencia.objects.de(pyme_a).filter(diagnostico=diagnostico)) == [evidencia]
    with transaction.atomic():
        with pytest.raises(IntegrityError):
            Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, estado="completo")


def test_borrador_referencia_alerta_y_repuesto(pyme_a, maquina_a, crear_borrador):
    alerta = Alerta.objects.create(
        pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.82"), umbral=Decimal("0.70"),
    )
    repuesto = Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento 6205-2RS", precio=Decimal("1250.00"))
    borrador = crear_borrador(pyme_a, maquina_a, alerta=alerta, repuesto=repuesto)
    assert borrador.alerta == alerta
    assert borrador.repuesto == repuesto
    with transaction.atomic():
        with pytest.raises(IntegrityError):
            crear_borrador(pyme_a, maquina_a, alerta=alerta, repuesto=repuesto)
