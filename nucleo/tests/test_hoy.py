"""Cola «Hoy»: priorización en el servidor, aislamiento por PYME, permiso y carga parcial."""
from datetime import date, timedelta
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
    admin = crear_usuario(Rol.TECNICO, pyme_a)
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


def test_una_revision_vencida_aparece_en_hoy_sin_esperar_al_aviso(db, pyme_a, maquina_a, crear_usuario):
    """ADR 0062 y 0069: Hoy calcula en el momento; no depende de la tarea diaria ni de avisos sin leer."""
    maquina_a.fecha_compra = date(2020, 1, 1)
    maquina_a.costo_hora_paro = Decimal("500")
    maquina_a.save()
    cliente = APIClient()
    cliente.force_authenticate(crear_usuario(Rol.TECNICO, pyme_a))

    grupo = cliente.get(URL).json()["grupos"]["mantenimiento"]

    assert [(i["tipo"], i["maquina_id"]) for i in grupo["items"]] == [("mantenimiento", maquina_a.pk)]
    assert maquina_a.nombre in grupo["items"][0]["titulo"]
    assert "2020-06-29" in grupo["items"][0]["detalle"]
    assert cliente.get(URL).json()["conteos"]["mantenimiento"] == 1


def test_al_registrar_la_revision_sale_de_hoy_aunque_el_aviso_siga_sin_leer(db, pyme_a, maquina_a, crear_usuario):
    from aplicaciones.notificaciones.models import Notificacion

    maquina_a.fecha_compra = date(2020, 1, 1)
    maquina_a.save()
    tecnico = crear_usuario(Rol.TECNICO, pyme_a)
    Notificacion.objects.create(pyme=pyme_a, tipo=Notificacion.Tipo.MANTENIMIENTO, titulo="Viejo", cuerpo="Viejo.",
                                referencia_id=f"maquina:{maquina_a.pk}:2020-06-29")
    ahora = timezone.now()
    Paro.objects.create(pyme=pyme_a, maquina=maquina_a, inicio=ahora - timedelta(hours=1), fin=ahora,
                        tipo="planificado", causa="Revisión", captured_at=ahora, registrado_por=tecnico)
    cliente = APIClient()
    cliente.force_authenticate(tecnico)

    assert cliente.get(URL).json()["grupos"]["mantenimiento"]["items"] == []


def test_no_mezcla_datos_de_otra_pyme(db, pyme_a, pyme_b, maquina_a, maquina_b, crear_usuario, crear_borrador):
    admin = crear_usuario(Rol.TECNICO, pyme_a)
    crear_borrador(pyme_b, maquina_b, monto=Decimal("4000.00"))

    cliente = APIClient()
    cliente.force_authenticate(admin)
    r = cliente.get(URL)
    assert r.status_code == 200
    assert r.json()["grupos"]["decision"]["items"] == []


def test_una_alerta_en_proceso_va_a_analisis_y_no_a_decision(db, pyme_a, maquina_a, crear_usuario):
    admin = crear_usuario(Rol.TECNICO, pyme_a)
    alerta = Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.80"), umbral=Decimal("0.70"))
    Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, estado=EstadoDiagnostico.EN_PROCESO)

    cliente = APIClient()
    cliente.force_authenticate(admin)
    grupos = cliente.get(URL).json()["grupos"]

    assert [i["id"] for i in grupos["analisis"]["items"]] == [alerta.pk]
    assert grupos["decision"]["items"] == []


def test_un_grupo_roto_no_tumba_los_otros(db, pyme_a, maquina_a, crear_usuario, crear_borrador, monkeypatch):
    admin = crear_usuario(Rol.TECNICO, pyme_a)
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
