"""Cola «Hoy»: priorización en el servidor, aislamiento por PYME, permiso y carga parcial."""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.alertas.models import Alerta, Diagnostico, EstadoDiagnostico
from aplicaciones.hoy import vistas as hoy
from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol

URL = "/api/v1/hoy/"


def crear_paro(pyme, maquina, usuario, *, abierto=True):
    inicio = timezone.now() - timedelta(hours=2)
    return Paro.objects.create(
        pyme=pyme, maquina=maquina, inicio=inicio,
        fin=None if abierto else inicio + timedelta(hours=1),
        tipo="no_planificado", causa="Atasco en husillo",
        captured_at=inicio, registrado_por=usuario,
    )


def test_admin_recibe_los_tres_grupos_con_la_prioridad_del_servidor(db, pyme_a, maquina_a, crear_usuario, crear_borrador):
    admin = crear_usuario(Rol.ADMIN, pyme_a)
    crear_borrador(pyme_a, maquina_a, monto=Decimal("900.00"))
    crear_borrador(pyme_a, maquina_a, monto=Decimal("1500.00"))
    alerta = Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.90"), umbral=Decimal("0.70"))
    Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, estado=EstadoDiagnostico.COMPLETO, causa_probable="Desgaste")
    paro = crear_paro(pyme_a, maquina_a, admin)

    cliente = APIClient()
    cliente.force_authenticate(admin)
    r = cliente.get(URL)

    assert r.status_code == 200, r.content
    grupos = r.json()["grupos"]
    # Borradores primero, el de mayor monto antes; después la alerta sin borrador.
    assert [i["monto"] for i in grupos["decision"]["items"] if i["tipo"] == "borrador"] == ["1500.00", "900.00"]
    assert grupos["decision"]["items"][-1]["tipo"] == "alerta"
    assert grupos["operacion"]["items"][0]["id"] == paro.pk
    assert grupos["operacion"]["items"][0]["estado"] == "abierto"
    assert r.json()["conteos"]["operacion"] == 1


def test_el_tecnico_no_ve_la_cola(db, pyme_a, crear_usuario):
    cliente = APIClient()
    cliente.force_authenticate(crear_usuario(Rol.TECNICO, pyme_a))
    assert cliente.get(URL).status_code == 403


def test_el_mantenimiento_por_fecha_de_compra_aparece_en_hoy(db, pyme_a, maquina_a, crear_usuario):
    """ADR 0062: una PYME sin sensores no ve la cola vacía si tiene un mantenimiento pendiente."""
    from aplicaciones.notificaciones.models import Notificacion

    Notificacion.objects.create(
        pyme=pyme_a, tipo=Notificacion.Tipo.MANTENIMIENTO, titulo="Mantenimiento sugerido para Torno CNC 03",
        cuerpo="Fecha sugerida: 2026-06-30.", referencia_id=f"maquina:{maquina_a.pk}:2026-06-30",
    )
    cliente = APIClient()
    cliente.force_authenticate(crear_usuario(Rol.ADMIN, pyme_a))

    grupo = cliente.get(URL).json()["grupos"]["mantenimiento"]

    assert [i["tipo"] for i in grupo["items"]] == ["mantenimiento"]
    assert grupo["items"][0]["maquina_id"] == maquina_a.pk
    assert cliente.get(URL).json()["conteos"]["mantenimiento"] == 1


def test_un_mantenimiento_ya_leido_no_ocupa_hoy(db, pyme_a, crear_usuario):
    from aplicaciones.notificaciones.models import Notificacion

    Notificacion.objects.create(pyme=pyme_a, tipo=Notificacion.Tipo.MANTENIMIENTO, titulo="Viejo",
                                cuerpo="Ya leído.", leida=True)
    cliente = APIClient()
    cliente.force_authenticate(crear_usuario(Rol.ADMIN, pyme_a))
    assert cliente.get(URL).json()["grupos"]["mantenimiento"]["items"] == []


def test_no_mezcla_datos_de_otra_pyme(db, pyme_a, pyme_b, maquina_a, maquina_b, crear_usuario, crear_borrador):
    admin = crear_usuario(Rol.ADMIN, pyme_a)
    crear_borrador(pyme_b, maquina_b, monto=Decimal("4000.00"))

    cliente = APIClient()
    cliente.force_authenticate(admin)
    r = cliente.get(URL)
    assert r.status_code == 200
    assert r.json()["grupos"]["decision"]["items"] == []


def test_una_alerta_en_proceso_va_a_analisis_y_no_a_decision(db, pyme_a, maquina_a, crear_usuario):
    admin = crear_usuario(Rol.ADMIN, pyme_a)
    alerta = Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.80"), umbral=Decimal("0.70"))
    Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, estado=EstadoDiagnostico.EN_PROCESO)

    cliente = APIClient()
    cliente.force_authenticate(admin)
    grupos = cliente.get(URL).json()["grupos"]

    assert [i["id"] for i in grupos["analisis"]["items"]] == [alerta.pk]
    assert grupos["decision"]["items"] == []


def test_un_grupo_roto_no_tumba_los_otros(db, pyme_a, maquina_a, crear_usuario, crear_borrador, monkeypatch):
    admin = crear_usuario(Rol.ADMIN, pyme_a)
    crear_borrador(pyme_a, maquina_a)
    crear_paro(pyme_a, maquina_a, admin)

    def falla(_pyme):
        raise RuntimeError("grupo roto")

    monkeypatch.setitem(hoy.CALCULADORES, "operacion", falla)
    cliente = APIClient()
    cliente.force_authenticate(admin)
    r = cliente.get(URL)

    assert r.status_code == 200
    grupos = r.json()["grupos"]
    assert grupos["operacion"]["error"] is not None
    assert grupos["decision"]["error"] is None
    assert len(grupos["decision"]["items"]) == 1
