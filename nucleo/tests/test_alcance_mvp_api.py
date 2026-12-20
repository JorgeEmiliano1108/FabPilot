"""RF-20…RF-23 y ADR 0033/0034: API del alcance final del MVP.

Cada endpoint se prueba por su interfaz pública con un token real de usuario: roles,
aislamiento por PYME (404) y las reglas de la bitácora de solo inserción.
"""
from decimal import Decimal

from aplicaciones.alertas.models import Alerta
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Componente
from nucleo_comun.roles import Rol


# P-U14 y P-S19: crear, listar y desactivar solo con el rol permitido; R-04 no edita (RF-23, RF-28).
def test_r01_hace_crud_de_componentes_y_r04_solo_puede_listar(crear_usuario, cliente_de, pyme_a):
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="tec@prueba.mx"))

    assert admin.post("/api/v1/componentes/", {"nombre": "Husillo", "tipo": "mecanico"}, format="json").status_code == 201
    assert tecnico.post("/api/v1/componentes/", {"nombre": "Otro", "tipo": "mecanico"}, format="json").status_code == 403
    assert tecnico.get("/api/v1/componentes/").status_code == 200

    componente = Componente.objects.de(pyme_a).get()
    assert admin.patch(f"/api/v1/componentes/{componente.pk}/", {"aprobado": True, "fuente": "Fab", "url_oficial": "https://fab.mx", "fecha_verificacion": "2026-11-23"}, format="json").status_code == 200
    assert admin.post(f"/api/v1/componentes/{componente.pk}/desactivar/").status_code == 200
    assert Componente.objects.de(pyme_a).get().activo is False
    assert Entrada.objects.de(pyme_a).count() == 3  # crear, editar, desactivar


def test_si_falla_la_bitacora_no_queda_el_componente(crear_usuario, cliente_de, pyme_a, monkeypatch):
    """DT-102: el alta y su entrada de bitácora son una sola unidad."""
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    monkeypatch.setattr(Entrada.objects, "create", lambda **k: (_ for _ in ()).throw(RuntimeError("fallo")))

    r = admin.post("/api/v1/componentes/", {"nombre": "Husillo", "tipo": "mecanico"}, format="json")

    assert r.status_code == 500
    assert not Componente.objects.de(pyme_a).exists()


def test_si_falla_la_bitacora_el_componente_sigue_activo(crear_usuario, cliente_de, pyme_a, monkeypatch):
    """DT-37: desactivar y su entrada de bitácora son una sola unidad."""
    componente = Componente.objects.create(pyme=pyme_a, nombre="Husillo", tipo="mecanico")
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    admin.raise_request_exception = False
    monkeypatch.setattr(Entrada.objects, "create", lambda **k: (_ for _ in ()).throw(RuntimeError("fallo")))

    r = admin.post(f"/api/v1/componentes/{componente.pk}/desactivar/")

    assert r.status_code == 500
    componente.refresh_from_db()
    assert componente.activo is True


def test_componente_ajeno_es_404(crear_usuario, cliente_de, pyme_a, pyme_b):
    ajeno = Componente.objects.create(pyme=pyme_b, nombre="Ajeno", tipo="mecanico")
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    assert cliente.get(f"/api/v1/componentes/{ajeno.pk}/").status_code == 404


def test_r04_escribe_bitacora_tecnica_por_maquina(crear_usuario, cliente_de, pyme_a, maquina_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = tecnico.post("/api/v1/bitacora/", {"maquina": maquina_a.pk, "accion": "Revisión de husillo"}, format="json")
    assert r.status_code == 201, r.content
    entrada = Entrada.objects.de(pyme_a).get()
    assert entrada.actor_tipo == "persona" and entrada.maquina == maquina_a
    # R-04 solo lee la bitácora de la máquina que elige; sin máquina la petición no tiene sentido (RF-20).
    assert tecnico.get("/api/v1/bitacora/").status_code == 400
    assert tecnico.get("/api/v1/bitacora/", {"maquina": maquina_a.pk}).status_code == 200


def test_reenviar_un_paro_con_el_mismo_uuid_no_crea_duplicado(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    cuerpo = {"uuid_cliente": "11111111-1111-4111-8111-111111111111", "maquina": maquina_a.pk,
              "inicio": "2026-11-26T12:00:00Z", "fin": None, "tipo": "no_planificado", "causa": "Idempotencia"}
    primero = cliente.post("/api/v1/paros/", cuerpo, format="json")
    segundo = cliente.post("/api/v1/paros/", cuerpo, format="json")
    assert primero.status_code == 201
    assert segundo.status_code == 200 and segundo.json()["duplicado"] is True
    assert primero.json()["id"] == segundo.json()["id"]


def test_uuid_invalido_se_rechaza(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.post("/api/v1/paros/", {"uuid_cliente": "no-uuid", "maquina": maquina_a.pk,
                     "inicio": "2026-11-26T12:00:00Z", "fin": None, "tipo": "no_planificado", "causa": "x"}, format="json")
    assert r.status_code == 422
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]
    assert "uuid_cliente" in r.json()["campos"]


def _paro_abierto(cliente, maquina, inicio="2026-11-30T08:00:00Z"):
    return cliente.post("/api/v1/paros/", {
        "maquina": maquina.pk, "inicio": inicio, "fin": None,
        "tipo": "no_planificado", "causa": "Falla para cerrar",
    }, format="json")


def test_r04_cierra_un_paro_abierto_y_queda_en_bitacora(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="cierre1@prueba.mx"))
    paro = _paro_abierto(cliente, maquina_a)
    assert paro.status_code == 201

    cierre = cliente.patch(f"/api/v1/paros/{paro.json()['id']}/cerrar/",
                           {"fin": "2026-11-30T09:30:00Z"}, format="json")
    assert cierre.status_code == 200, cierre.content
    assert cierre.json()["fin"] is not None
    entrada = Entrada.objects.de(pyme_a).get()
    assert entrada.referencia == f"paro:{paro.json()['id']}"
    assert entrada.actor_tipo == "persona" and entrada.maquina == maquina_a


# P-U03: un paro con fin anterior al inicio se rechaza (422); el CSV lo cubre test_validacion_del_csv.py.
def test_cerrar_dos_veces_da_409_y_fin_anterior_da_422(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="cierre2@prueba.mx"))
    paro = _paro_abierto(cliente, maquina_a).json()["id"]
    anterior = cliente.patch(f"/api/v1/paros/{paro}/cerrar/", {"fin": "2026-11-30T07:00:00Z"}, format="json")
    assert anterior.status_code == 422
    assert anterior["Content-Type"].startswith("application/problem+json"), anterior["Content-Type"]
    assert cliente.patch(f"/api/v1/paros/{paro}/cerrar/", {"fin": "2026-11-30T10:00:00Z"}, format="json").status_code == 200
    assert cliente.patch(f"/api/v1/paros/{paro}/cerrar/", {"fin": "2026-11-30T11:00:00Z"}, format="json").status_code == 409


def test_solo_r01_corrige_un_paro_cerrado(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a):
    tecnico = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="cierre3t@prueba.mx"))
    admin = cliente_de(crear_usuario(Rol.ADMIN, pyme_a, email="cierre3a@prueba.mx"))
    ajeno = cliente_de(crear_usuario(Rol.ADMIN, pyme_b, email="cierre3b@prueba.mx"))
    paro = _paro_abierto(tecnico, maquina_a).json()["id"]
    tecnico.patch(f"/api/v1/paros/{paro}/cerrar/", {"fin": "2026-11-30T10:00:00Z"}, format="json")

    assert tecnico.patch(f"/api/v1/paros/{paro}/corregir/", {"causa": "Ajuste"}, format="json").status_code == 403
    assert ajeno.patch(f"/api/v1/paros/{paro}/corregir/", {"causa": "Ajuste"}, format="json").status_code == 404
    correccion = admin.patch(f"/api/v1/paros/{paro}/corregir/", {"causa": "Causa corregida"}, format="json")
    assert correccion.status_code == 200, correccion.content
    assert correccion.json()["causa"] == "Causa corregida"
    invalido = admin.patch(f"/api/v1/paros/{paro}/corregir/", {"fin": "2020-01-01T00:00:00Z"}, format="json")
    assert invalido.status_code == 422
    assert invalido["Content-Type"].startswith("application/problem+json"), invalido["Content-Type"]


# P-U12: historial filtrado por máquina y por PYME (RF-21).
def test_historial_por_maquina_esta_paginado_y_aislado(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a, maquina_b):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.get("/api/v1/paros/", {"maquina_id": maquina_a.pk, "limite": 5, "offset": 0})
    assert r.status_code == 200 and r.json()["limite"] == 5
    assert cliente.get("/api/v1/paros/", {"maquina_id": maquina_b.pk}).json()["total"] == 0


def test_informe_markdown_aisla_por_pyme_y_enmascara_numero_de_serie(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a, maquina_b):
    maquina_a.numero_serie = "CNC-03-2024-001"
    maquina_a.save(update_fields=["numero_serie"])
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    ajeno = cliente.get("/api/v1/informes/tecnico/", {"maquina_id": maquina_b.pk})
    assert ajeno.status_code == 404

    r = cliente.get("/api/v1/informes/tecnico/", {"maquina_id": maquina_a.pk})
    assert r.status_code == 200 and r["Content-Type"].startswith("text/markdown")
    assert "CNC-03-2024-001" not in r.content.decode()
    assert "*" * 11 + "-001" in r.content.decode()
    assert "No extrapolables" in r.content.decode()


def test_listados_de_observabilidad_aislan_por_pyme(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_b):
    cliente = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    Alerta.objects.create(pyme=pyme_b, maquina=maquina_b, puntaje=Decimal("0.9"), umbral=Decimal("0.7"))
    assert cliente.get("/api/v1/alertas/").json()["results"] == []
    assert cliente.get("/api/v1/diagnosticos/").json()["results"] == []
