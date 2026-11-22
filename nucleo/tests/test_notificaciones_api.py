"""F-8 / RF-12 / P-I03 / P-S02 / P-S10: API de notificaciones y su creación. Solo R-01, solo su PYME, sin datos sensibles."""

from django.utils import timezone

from aplicaciones.alertas.models import Alerta
from aplicaciones.notificaciones.models import Notificacion
from nucleo_comun.roles import Rol

URL = "/api/v1/notificaciones/"


def sembrar(pyme, usuario, *, leida=False):
    from aplicaciones.activos.models import Maquina
    import uuid
    maquina, _ = Maquina.objects.sin_filtro_de_pyme().get_or_create(pyme=pyme, nombre="M", defaults={"umbral": 0.7})
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme, maquina=maquina,
        codigo=f"A-{uuid.uuid4().hex[:10]}", puntaje=0.85, umbral=0.7, fecha=timezone.now(),
        estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por="1",
    )
    n = Notificacion.objects.create(
        pyme=pyme, usuario=usuario, tipo="alerta", titulo="Nueva alerta en su máquina",
        leida=leida, leida_en=timezone.now() if leida else None, alerta=alerta,
        creado_por_tipo="cuenta_de_servicio", creado_por="SA-03",
    )
    return n


def test_el_administrador_ve_solo_sus_notificaciones_y_las_de_otra_pyme_no_existen(crear_usuario, cliente_de, pyme_a, pyme_b):
    a = crear_usuario(Rol.ADMIN, pyme_a, "a@prueba.mx")
    b = crear_usuario(Rol.ADMIN, pyme_b, "b@prueba.mx")
    propia = sembrar(pyme_a, a)
    sembrar(pyme_b, b)
    c = cliente_de(a)
    r = c.get(URL)
    assert r.status_code == 200
    assert [n["id"] for n in r.json()["results"]] == [propia.pk]


def test_el_tecnico_no_tiene_acceso(crear_usuario, cliente_de, pyme_a):
    t = crear_usuario(Rol.TECNICO, pyme_a)
    sembrar(pyme_a, crear_usuario(Rol.ADMIN, pyme_a, "adm@prueba.mx"))
    assert cliente_de(t).get(URL).status_code == 403


def test_marcar_como_leida_solo_la_propia(crear_usuario, cliente_de, pyme_a):
    a = crear_usuario(Rol.ADMIN, pyme_a)
    otro = crear_usuario(Rol.ADMIN, pyme_a, "otro-admin@prueba.mx")
    n = sembrar(pyme_a, a)
    ajena = sembrar(pyme_a, otro)
    assert cliente_de(a).post(f"{URL}{ajena.pk}/leer/", {}, format="json").status_code == 404
    r = cliente_de(a).post(f"{URL}{n.pk}/leer/", {}, format="json")
    assert r.status_code == 200
    n.refresh_from_db(); ajena.refresh_from_db()
    assert n.leida is True and n.leida_en is not None
    assert ajena.leida is False


def test_marcar_todas_como_leidas(crear_usuario, cliente_de, pyme_a):
    a = crear_usuario(Rol.ADMIN, pyme_a)
    sembrar(pyme_a, a)
    sembrar(pyme_a, a)
    assert cliente_de(a).post(f"{URL}leer-todas/", {}, format="json").status_code == 200
    assert Notificacion.objects.de(pyme_a).filter(leida=False).count() == 0


def test_crear_alerta_genera_notificacion_para_los_administradores(crear_usuario, cliente_de, pyme_a, maquina_a):
    from tests.claves import token as firmar
    import time
    a = crear_usuario(Rol.ADMIN, pyme_a)
    crear_usuario(Rol.TECNICO, pyme_a, "tec@prueba.mx")
    c = cliente_de(a)
    tk = firmar("SA-03", scope="alertas:crear", pyme=pyme_a.pk, exp=int(time.time()) + 300)
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    r = c.post("/api/interno/v1/alertas/", {"maquina_id": maquina_a.pk, "puntaje": 0.85}, format="json")
    assert r.status_code == 201
    assert Notificacion.objects.de(pyme_a).filter(usuario=a, tipo="alerta").count() == 1


def test_el_destinatario_debe_ser_de_la_pyme(crear_usuario, pyme_a, pyme_b, maquina_a):
    from aplicaciones.notificaciones.casos_de_uso import crear_notificacion
    ajeno = crear_usuario(Rol.ADMIN, pyme_b, "ajeno@prueba.mx")
    alerta = Alerta.objects.sin_filtro_de_pyme().create(
        pyme=pyme_a, maquina=maquina_a, codigo="A-X", puntaje=0.85, umbral=maquina_a.umbral,
        fecha=timezone.now(), estado=Alerta.Estado.COMPLETA, creado_por_tipo="persona", creado_por="1",
    )
    try:
        crear_notificacion(pyme=pyme_a, usuario=ajeno, tipo="alerta", titulo="Alerta", alerta=alerta)
    except ValueError:
        pass
    else:
        raise AssertionError("debía rechazar un destinatario de otra PYME")
    assert not Notificacion.objects.sin_filtro_de_pyme().exists()
