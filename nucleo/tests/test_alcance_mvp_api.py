"""RF-20…RF-23 y ADR 0033/0034: API del alcance final del MVP.

Cada endpoint se prueba por su interfaz pública con un token real de usuario: roles,
aislamiento por PYME (404) y las reglas de la bitácora de solo inserción.
"""
from decimal import Decimal

from aplicaciones.alertas.models import Alerta
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Componente, Repuesto
from nucleo_comun.roles import Rol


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
    assert tecnico.get("/api/v1/bitacora/").status_code == 403  # solo R-01 lee la bitácora de auditoría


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
    assert cliente.get("/api/v1/alertas/").json() == []
    assert cliente.get("/api/v1/diagnosticos/").json() == []
