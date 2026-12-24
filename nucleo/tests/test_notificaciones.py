"""P-I03 · Notificaciones de la PYME (RF-02, Matriz §6.1): solo el Técnico, sin borrado físico.

Cada prueba entra por la API pública con un token real de usuario; el modelo se importa
en el cuerpo para que la primera prueba falle en rojo antes de crear la aplicación.
"""
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.claves import token as firmar

URL = "/api/v1/notificaciones/"


def test_el_tecnico_ve_solo_sus_notificaciones_de_mas_reciente_a_mas_antigua(
    crear_usuario, cliente_de, pyme_a, pyme_b
):
    from aplicaciones.notificaciones.models import Notificacion

    antigua = Notificacion.objects.create(pyme=pyme_a, tipo="alerta", titulo="Anterior", cuerpo="Uno")
    Notificacion.objects.create(pyme=pyme_a, tipo="mantenimiento", titulo="Reciente", cuerpo="Dos")
    Notificacion.objects.de(pyme_a).filter(pk=antigua.pk).update(creado=timezone.now() - timedelta(days=1))
    Notificacion.objects.create(pyme=pyme_b, tipo="alerta", titulo="Ajena", cuerpo="Tres")

    for correo in ("uno@prueba.mx", "dos@prueba.mx"):
        cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email=correo))
        r = cliente.get(URL)
        assert r.status_code == 200, r.content
        assert [n["titulo"] for n in r.json()["results"]] == ["Reciente", "Anterior"]


def test_sin_leer_cuenta_solo_las_no_leidas_de_la_pyme(crear_usuario, cliente_de, pyme_a, pyme_b):
    from aplicaciones.notificaciones.models import Notificacion

    Notificacion.objects.create(pyme=pyme_a, tipo="alerta", titulo="Sin leer", cuerpo="Uno")
    Notificacion.objects.create(pyme=pyme_a, tipo="borrador", titulo="Leída", cuerpo="Dos", leida=True)
    Notificacion.objects.create(pyme=pyme_b, tipo="alerta", titulo="Ajena", cuerpo="Tres")

    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert cliente.get("/api/v1/notificaciones/sin-leer/").json() == {"cantidad": 1}


def test_marcar_leida_devuelve_la_notificacion_y_no_expone_la_pyme(crear_usuario, cliente_de, pyme_a):
    from aplicaciones.notificaciones.models import Notificacion

    nota = Notificacion.objects.create(pyme=pyme_a, tipo="alerta", titulo="Alerta", cuerpo="Dos")
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    r = cliente.post(f"/api/v1/notificaciones/{nota.pk}/leer/")

    assert r.status_code == 200, r.content
    assert set(r.json()) == {"id", "tipo", "titulo", "cuerpo", "leida", "creado", "contexto"}
    assert r.json()["leida"] is True
    assert r.json()["contexto"] == {}
    nota.refresh_from_db()
    assert nota.leida is True


def test_el_aviso_de_modo_basico_expone_la_maquina_sin_pagina(crear_usuario, cliente_de, pyme_a, maquina_a):
    """ADR 0062: `maquina:<id>:<fecha>` — el contexto lleva la Máquina y ninguna página de Manual."""
    from aplicaciones.notificaciones.models import Notificacion

    Notificacion.objects.create(pyme=pyme_a, tipo="mantenimiento", titulo="Mantenimiento",
                                cuerpo="Por fecha de compra.", referencia_id=f"maquina:{maquina_a.pk}:2026-06-30")
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    nota = cliente.get("/api/v1/notificaciones/").json()["results"][0]

    assert nota["contexto"] == {"tipo": "mantenimiento", "maquina_id": maquina_a.pk}


def test_marcar_todas_lee_solo_las_de_la_pyme(crear_usuario, cliente_de, pyme_a, pyme_b):
    from aplicaciones.notificaciones.models import Notificacion

    Notificacion.objects.create(pyme=pyme_a, tipo="alerta", titulo="Una", cuerpo="Uno")
    Notificacion.objects.create(pyme=pyme_a, tipo="borrador", titulo="Dos", cuerpo="Dos")
    Notificacion.objects.create(pyme=pyme_a, tipo="alerta", titulo="Ya leída", cuerpo="Tres", leida=True)
    ajena = Notificacion.objects.create(pyme=pyme_b, tipo="alerta", titulo="Ajena", cuerpo="Cuatro")
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    r = cliente.post("/api/v1/notificaciones/leer-todas/")

    assert r.status_code == 200, r.content
    assert r.json() == {"cantidad": 2}
    assert not Notificacion.objects.de(pyme_a).filter(leida=False).exists()
    ajena.refresh_from_db()
    assert ajena.leida is False


def test_marcar_leida_de_otra_pyme_es_404_y_no_la_cambia(crear_usuario, cliente_de, pyme_a, pyme_b):
    from aplicaciones.notificaciones.models import Notificacion

    ajena = Notificacion.objects.create(pyme=pyme_b, tipo="alerta", titulo="Ajena", cuerpo="Dos")
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    assert cliente.post(f"/api/v1/notificaciones/{ajena.pk}/leer/").status_code == 404
    ajena.refresh_from_db()
    assert ajena.leida is False


def test_no_hay_patch_ni_delete_y_el_rol_ajeno_se_deniega(crear_usuario, cliente_de, pyme_a):
    from aplicaciones.notificaciones.models import Notificacion

    nota = Notificacion.objects.create(pyme=pyme_a, tipo="alerta", titulo="Alerta", cuerpo="Dos")
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    # No hay detalle, PATCH ni DELETE: la ruta no existe (404), no solo el método.
    assert cliente.patch(f"/api/v1/notificaciones/{nota.pk}/", {"leida": True}).status_code == 404
    assert cliente.delete(f"/api/v1/notificaciones/{nota.pk}/").status_code == 404

    administrador = cliente_de(crear_usuario(Rol.ADMINISTRADOR, None))
    assert administrador.get(URL).status_code == 403
    assert administrador.get("/api/v1/notificaciones/sin-leer/").status_code == 403
    assert administrador.post(f"/api/v1/notificaciones/{nota.pk}/leer/").status_code == 403


def test_crear_alerta_crea_tambien_su_notificacion(db, pyme_a, maquina_a):
    from aplicaciones.alertas.models import Alerta
    from aplicaciones.notificaciones.models import Notificacion

    cliente = APIClient()
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-03', scope='alertas:crear', pyme=pyme_a.pk)}")

    r = cliente.post("/api/interno/v1/alertas/", {"maquina_id": maquina_a.pk, "puntaje": 0.85}, format="json")

    assert r.status_code == 201, r.content
    assert Alerta.objects.de(pyme_a).count() == 1
    nota = Notificacion.objects.de(pyme_a).get()
    assert nota.tipo == "alerta" and nota.leida is False
    assert maquina_a.nombre in nota.titulo and maquina_a.nombre in nota.cuerpo
    assert str(pyme_a.pk) not in nota.titulo + nota.cuerpo


def test_una_alerta_rechazada_no_deja_notificacion(db, pyme_a, maquina_a):
    from aplicaciones.notificaciones.models import Notificacion

    cliente = APIClient()
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-03', scope='alertas:crear', pyme=pyme_a.pk)}")

    r = cliente.post("/api/interno/v1/alertas/", {"maquina_id": maquina_a.pk, "puntaje": 0.50}, format="json")

    assert r.status_code == 422
    assert not Notificacion.objects.de(pyme_a).exists()
