"""S-04 / RF-11 / P-S08: el escritor único de la bitácora. Una entrada por acción, con su actor, su referencia y la
correlación de la petición; sin texto libre que pueda llevar datos personales. La entrada se escribe dentro de la
transacción del cambio: si la operación falla, no queda nada (lo prueban también las decisiones y la importación)."""
import pytest
from django.db import connection, transaction

from aplicaciones.bitacora.models import Entrada
from aplicaciones.bitacora.registrar import registrar_evento
from nucleo_comun.observabilidad import contexto
from nucleo_comun.roles import Rol


@pytest.fixture
def persona(crear_usuario, pyme_a):
    return crear_usuario(Rol.ADMIN, pyme_a, "admin@prueba.mx")


def test_una_accion_humana_escribe_una_entrada_correlacionada(pyme_a, persona):
    with contexto("peticion-123"), transaction.atomic():
        e = registrar_evento(pyme=pyme_a, usuario=persona, accion="aprobar borrador", referencia="borrador:7")
    e.refresh_from_db()
    assert (e.actor_tipo, e.usuario, e.cuenta_servicio, e.accion, e.referencia, e.request_id) == (
        "persona", persona, "", "aprobar borrador", "borrador:7", "peticion-123")


def test_fuera_de_una_peticion_no_inventa_correlacion(pyme_a, persona):
    with transaction.atomic():
        e = registrar_evento(pyme=pyme_a, usuario=persona, accion="aprobar borrador")
    assert e.request_id == ""


def test_una_accion_de_agente_guarda_cuenta_y_traza(pyme_a):
    with transaction.atomic():
        e = registrar_evento(pyme=pyme_a, cuenta_servicio="SA-02", accion="crear borrador", traza_id="traza-abc",
                             request_id="peticion-456")
    assert (e.actor_tipo, e.usuario, e.cuenta_servicio, e.traza_id, e.request_id) == (
        "agente", None, "SA-02", "traza-abc", "peticion-456")


def test_exige_exactamente_un_actor(pyme_a, persona):
    for kwargs in (
        {"usuario": persona, "cuenta_servicio": "SA-02"},
        {"usuario": None, "cuenta_servicio": ""},
    ):
        with pytest.raises(ValueError, match="exactamente un actor"):
            with transaction.atomic():
                registrar_evento(pyme=pyme_a, accion="aprobar borrador", **kwargs)
    assert Entrada.objects.de(pyme_a).count() == 0


def test_una_cuenta_de_servicio_necesita_formato_y_traza(pyme_a):
    for kwargs, motivo in (
        ({"cuenta_servicio": "SA-2", "traza_id": "traza-abc"}, r"SA-\d{2}"),
        ({"cuenta_servicio": "SA-02"}, "traza_id"),
    ):
        with pytest.raises(ValueError, match=motivo):
            with transaction.atomic():
                registrar_evento(pyme=pyme_a, usuario=None, accion="crear borrador", **kwargs)
    assert Entrada.objects.de(pyme_a).count() == 0


@pytest.mark.parametrize("cambios", [
    {"accion": "aprobar borrador de persona@ejemplo.com"},
    {"accion": "aprobar\nborrador"},
    {"accion": "Aprobar borrador"},
    {"referencia": "correo:persona@ejemplo.com"},
    {"referencia": "borrador"},
    {"traza_id": "persona@ejemplo.com"},
    {"request_id": "persona@ejemplo.com"},
])
def test_rechaza_texto_libre_o_pii_en_los_campos(cambios, pyme_a, persona):
    datos = {"pyme": pyme_a, "usuario": persona, "accion": "aprobar borrador"} | cambios
    with pytest.raises(ValueError):
        with transaction.atomic():
            registrar_evento(**datos)
    assert Entrada.objects.de(pyme_a).count() == 0


def test_la_entrada_no_sobrevive_si_la_operacion_falla(pyme_a, persona):
    with pytest.raises(RuntimeError, match="fallo"):
        with transaction.atomic():
            registrar_evento(pyme=pyme_a, usuario=persona, accion="aprobar borrador")
            raise RuntimeError("fallo después de escribir")
    assert Entrada.objects.de(pyme_a).count() == 0


def test_una_insercion_del_codigo_anterior_sin_request_id_sigue_funcionando(pyme_a):
    """Compatibilidad del despliegue: el proceso anterior a S-04 no conoce la columna y la omite al insertar."""
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO bitacora_entrada "
            "(pyme_id, actor_tipo, usuario_id, cuenta_servicio, accion, traza_id, referencia, creado) "
            "VALUES (%s, %s, NULL, '', %s, '', '', now())",
            [pyme_a.pk, "persona", "aprobar borrador"],
        )
        cursor.execute("SELECT request_id FROM bitacora_entrada ORDER BY id DESC LIMIT 1")
        assert cursor.fetchone() == ("",)
