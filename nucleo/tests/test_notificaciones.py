"""F-1 / DT-18 / RF-12: `Notificacion` con metadatos ADR 0016, aislamiento por PYME (P-S02) y rol (P-S07/S10).

No hay endpoint todavía (F-8): las garantías se prueban en el modelo y en el gestor obligatorio.
"""
from itertools import count

import pytest
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from aplicaciones.alertas.models import Alerta
from aplicaciones.notificaciones.models import Notificacion
from nucleo_comun.pyme import ConsultaSinPyme
from nucleo_comun.roles import Rol


_secuencia = count(1)


def crear_alerta(pyme, maquina, usuario):
    return Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme, maquina=maquina, codigo=f"A-N-{next(_secuencia)}", puntaje=0.82, umbral=maquina.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por=str(usuario.pk),
    )


def crear_notificacion(pyme, usuario, maquina=None, **extra):
    """Por defecto referencia una alerta: toda notificación apunta a algo (restricción de la base)."""
    alerta = extra.get("alerta")
    if alerta is None and "borrador" not in extra:
        maquina = maquina or __import__("aplicaciones.activos.models", fromlist=["Maquina"]).Maquina.objects.de(pyme).first()
        if maquina is None:
            from aplicaciones.activos.models import Maquina
            maquina = Maquina.objects.sin_filtro_de_pyme().create(pyme=pyme, nombre=f"M-{pyme.pk}", umbral=0.7)
        alerta = crear_alerta(pyme, maquina, usuario)
    datos = dict(
        pyme=pyme, usuario=usuario, titulo="Nueva alerta en su máquina", tipo="alerta",
        creado_por_tipo="cuenta_de_servicio", creado_por="SA-02",
    ) | extra
    if "borrador" in datos and "alerta" not in datos:
        datos["tipo"] = "borrador"
        datos.pop("alerta", None)
    datos.setdefault("alerta", alerta if "borrador" not in datos else None)
    return Notificacion.objects.create(**datos)


def test_una_notificacion_nueva_no_esta_leida_y_lleva_los_metadatos_del_adr_0016(pyme_a, crear_usuario):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    n = crear_notificacion(pyme_a, u)
    n.refresh_from_db()
    assert n.leida is False and n.creado_en is not None
    assert (n.pyme, n.creado_por_tipo, n.creado_por) == (pyme_a, "cuenta_de_servicio", "SA-02")
    assert isinstance(n.pk, int)


def test_el_gestor_obligatorio_no_admite_consulta_sin_pyme(pyme_a, crear_usuario):
    crear_notificacion(pyme_a, crear_usuario(Rol.ADMIN, pyme_a))
    with pytest.raises(ConsultaSinPyme):
        list(Notificacion.objects.all())
    with pytest.raises(ConsultaSinPyme):
        Notificacion.objects.count()


def test_el_gestor_devuelve_solo_las_notificaciones_de_mi_pyme(pyme_a, pyme_b, crear_usuario):
    propia = crear_notificacion(pyme_a, crear_usuario(Rol.ADMIN, pyme_a, "admin-a@prueba.mx"), titulo="Propia")
    crear_notificacion(pyme_b, crear_usuario(Rol.ADMIN, pyme_b, "admin-b@prueba.mx"), titulo="Ajena")
    assert list(Notificacion.objects.de(pyme_a)) == [propia]


@pytest.mark.parametrize("cambio", [
    {"creado_por_tipo": "robot"},
    {"titulo": ""},
], ids=["tipo_creador", "titulo_vacio"])
def test_la_base_rechaza_una_notificacion_invalida(cambio, pyme_a, crear_usuario):
    with pytest.raises(IntegrityError), transaction.atomic():
        crear_notificacion(pyme_a, crear_usuario(Rol.ADMIN, pyme_a), **cambio)


def test_una_notificacion_debe_referenciar_una_alerta_o_un_borrador_no_ninguno(pyme_a, crear_usuario):
    from aplicaciones.activos.models import Maquina
    u = crear_usuario(Rol.ADMIN, pyme_a)
    Maquina.objects.sin_filtro_de_pyme().create(pyme=pyme_a, nombre="Sin referencia", umbral=0.7)
    with pytest.raises(IntegrityError), transaction.atomic():
        Notificacion.objects.create(
            pyme=pyme_a, usuario=u, titulo="Sin referencia", tipo="alerta", alerta=None, borrador=None,
            creado_por_tipo="cuenta_de_servicio", creado_por="SA-02",
        )


def test_una_notificacion_no_puede_referenciar_alerta_y_borrador_a_la_vez(
    pyme_a, crear_usuario, maquina_a, crear_borrador
):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, codigo="A-N", maquina=maquina_a, puntaje=0.82, umbral=maquina_a.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por=str(u.pk),
    )
    borrador = crear_borrador(pyme_a, maquina_a)
    with pytest.raises(IntegrityError), transaction.atomic():
        crear_notificacion(pyme_a, u, alerta=alerta, borrador=borrador)


def test_la_restriccion_de_titulo_se_cumple_aunque_se_escriba_sin_el_orm(pyme_a, crear_usuario):
    u = crear_usuario(Rol.ADMIN, pyme_a)
    n = crear_notificacion(pyme_a, u, titulo="Inicial")
    with pytest.raises(IntegrityError), transaction.atomic(), connection.cursor() as c:
        c.execute("UPDATE notificaciones_notificacion SET titulo = '' WHERE id = %s", [n.pk])
