"""El restablecimiento de la demo es seguro: solo PYME demo, orden FK y sin crecimiento."""
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection

from aplicaciones.activos.models import Maquina

from aplicaciones.alertas.models import Alerta
from aplicaciones.bitacora.models import Entrada
from aplicaciones.cuentas.models import Usuario
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.ordenes.models import Aprobacion, Borrador
from aplicaciones.pymes.models import Pyme


@pytest.fixture
def demo(monkeypatch):
    Usuario.objects.all().delete()
    Pyme.objects.all().delete()
    monkeypatch.setenv("SIMULAR_DEMO", "true")
    monkeypatch.setenv("DEMO_CLAVE", "clave-demo-solo-pruebas")
    call_command("sembrar_demo", verbosity=0)
    return Pyme.objects.get(pk=1)


@pytest.mark.django_db
def test_el_restablecimiento_borra_el_crecimiento_y_deja_un_solo_juego(demo):
    maquina = Alerta.objects.de(demo).first().maquina
    Alerta.objects.de(demo).create(pyme=demo, maquina=maquina, puntaje=Decimal("1.00"), umbral=Decimal("0.70"))
    Notificacion.objects.de(demo).create(pyme=demo, tipo="alerta", titulo="Extra", cuerpo="Crecimiento")

    call_command("limpiar_demo", verbosity=0)

    assert Alerta.objects.de(demo).count() == 1
    assert Alerta.objects.de(demo).first().diagnostico.estado == "completo"
    assert Notificacion.objects.de(demo).count() == 2
    assert Borrador.objects.de(demo).count() == 1
    assert Borrador.objects.de(demo).first().estado == "pendiente"
    assert Aprobacion.objects.de(demo).count() == 0
    assert Entrada.objects.de(demo).filter(accion="Demo restablecida (simulación)").exists()


@pytest.mark.django_db
def test_el_dataset_curado_cubre_las_interacciones_de_la_demo(demo):
    tipos = {n.tipo for n in Notificacion.objects.de(demo)}
    assert tipos == {"alerta", "mantenimiento"}
    assert all(not n.leida for n in Notificacion.objects.de(demo))
    assert Borrador.objects.de(demo).first().estado == "pendiente"
    assert Borrador.objects.de(demo).first().monto <= demo.limite_monto


@pytest.mark.django_db
def test_el_restablecimiento_no_toca_otra_pyme(demo):
    otra = Pyme.objects.create(pk=2, nombre="PYME ajena a la demo", limite_monto=Decimal("1000.00"))
    Notificacion.objects.create(pyme=otra, tipo="alerta", titulo="Ajena", cuerpo="No borrar")

    call_command("limpiar_demo", verbosity=0)

    assert Notificacion.objects.de(otra).count() == 1
    assert Pyme.objects.filter(pk=2).exists()


@pytest.mark.django_db
def test_falla_cerrado_sin_la_bandera_de_demo(demo, monkeypatch):
    monkeypatch.delenv("SIMULAR_DEMO", raising=False)
    with pytest.raises(CommandError):
        call_command("limpiar_demo", verbosity=0)
    assert Alerta.objects.de(demo).count() == 1


@pytest.mark.django_db
def test_arranque_estable_no_reinicia_la_demo(demo):
    call_command("limpiar_demo", si_crecio=True, verbosity=0)
    assert Alerta.objects.de(demo).count() == 1
    assert Notificacion.objects.de(demo).count() == 2
    assert not Entrada.objects.de(demo).filter(accion="Demo restablecida (simulación)").exists()


@pytest.mark.django_db
def test_arranque_con_crecimiento_si_reinicia_la_demo(demo):
    maquina = Alerta.objects.de(demo).first().maquina
    Alerta.objects.de(demo).create(pyme=demo, maquina=maquina, puntaje=Decimal("1.00"), umbral=Decimal("0.70"))

    call_command("limpiar_demo", si_crecio=True, verbosity=0)

    assert Alerta.objects.de(demo).count() == 1
    assert Entrada.objects.de(demo).filter(accion="Demo restablecida (simulación)").exists()


@pytest.mark.django_db
def test_restablecer_dos_veces_no_duplica(demo):
    call_command("limpiar_demo", verbosity=0)
    call_command("limpiar_demo", verbosity=0)
    assert Alerta.objects.de(demo).count() == 1
    assert Borrador.objects.de(demo).count() == 1
    assert Entrada.objects.de(demo).filter(accion="Demo restablecida (simulación)").count() == 1


@pytest.mark.django_db
def test_el_arranque_siembra_la_demo_en_una_base_nueva(monkeypatch):
    """La base gratuita de Render caduca: al recrearla, el arranque debe dejar la demo lista, no solo avisar."""
    monkeypatch.setenv("DEMO_CLAVE", "clave-demo-solo-pruebas")
    call_command("limpiar_demo", "--si-crecio", verbosity=0)
    assert Usuario.objects.filter(email="tecnico@demo.fabpilot.mx").exists()
    assert Pyme.objects.get(pk=1).nombre == "PYME Demo"


@pytest.mark.django_db
def test_el_arranque_no_siembra_junto_a_una_pyme_real(monkeypatch):
    monkeypatch.setenv("DEMO_CLAVE", "clave-demo-solo-pruebas")
    Pyme.objects.create(pk=1, nombre="Taller real", limite_monto="1000.00")
    with pytest.raises(CommandError):
        call_command("limpiar_demo", "--si-crecio", verbosity=0)
    assert not Usuario.objects.exists()


@pytest.mark.django_db
def test_despues_de_sembrar_el_alta_de_clientes_no_choca_con_los_ids_de_la_demo(monkeypatch):
    """La demo fija los ids 1, 7 y 9; el contador de la base tiene que quedar por encima."""
    Usuario.objects.all().delete()
    Pyme.objects.all().delete()
    with connection.cursor() as c:
        for tabla in ("pymes_pyme", "activos_maquina"):
            c.execute("SELECT setval(pg_get_serial_sequence(%s, 'id'), 1, false)", [tabla])
    monkeypatch.setenv("DEMO_CLAVE", "clave-demo-solo-pruebas")
    call_command("sembrar_demo", verbosity=0)

    cliente = Pyme.objects.create(nombre="Cliente real", limite_monto=Decimal("1"))
    for i in range(10):
        Maquina.objects.create(pyme=cliente, nombre=f"M{i}", umbral=Decimal("0.70"))
