"""ADR 0016 (DT-22): un solo formato de error (RFC 9457) y fechas en UTC con sufijo `Z`.

La prueba mira la frontera HTTP: el tipo de medio, los miembros del problema y que no se filtre
nada interno. El detalle es para el cliente; nunca códigos propios ni trazas (A10:2025).
"""

from rest_framework.test import APIClient

from nucleo_comun.roles import Rol


def problema(r, estado):
    assert r.status_code == estado, r.content
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]
    datos = r.json()
    assert datos["type"] == "about:blank" and datos["status"] == estado
    assert isinstance(datos["title"], str) and datos["title"]
    assert isinstance(datos["detail"], str) and datos["detail"]
    return datos


def test_sin_sesion_es_401_en_problem_json(db):
    problema(APIClient().get("/api/v1/maquinas/"), 401)


def test_recurso_de_otra_pyme_es_404_en_problem_json(cliente_de, crear_usuario, pyme_a, pyme_b, maquina_b):
    problema(cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get(f"/api/v1/maquinas/{maquina_b.pk}/"), 404)


def test_datos_invalidos_es_422_con_campos_como_extension(cliente_de, crear_usuario, pyme_a):
    """El 422 añade `campos` como miembro de extensión, no un objeto de error ad hoc."""
    r = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).post(
        "/api/v1/maquinas/", {"nombre": "", "umbral": "2"}, format="json")
    datos = problema(r, 422)
    assert set(datos["campos"]) == {"nombre", "fecha_compra", "umbral"}
    assert all(valor == [] for valor in datos["campos"].values())


def test_conflicto_es_409_en_problem_json(cliente_de, crear_usuario, pyme_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    cuerpo = {"nombre": "Torno repetido", "fecha_compra": "2026-01-15"}
    assert cliente.post("/api/v1/maquinas/", cuerpo, format="json").status_code == 201
    datos = problema(cliente.post("/api/v1/maquinas/", cuerpo, format="json"), 409)
    assert "409" not in datos["detail"] and "Traceback" not in datos["detail"]


def test_error_inesperado_es_500_en_problem_json_sin_detalle_interno(cliente_de, crear_usuario, pyme_a, monkeypatch):
    import aplicaciones.activos.vistas as vistas

    def roto(**kwargs):
        raise RuntimeError("secreto-interno: contraseña de la base")

    monkeypatch.setattr(vistas, "calcular_tablero", roto)
    r = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get("/api/v1/tablero/")
    datos = problema(r, 500)
    assert "secreto-interno" not in r.content.decode() and datos["detail"] == "Ocurrió un error. Inténtalo de nuevo."


def test_informe_sin_maquina_es_422_en_problem_json(cliente_de, crear_usuario, pyme_a):
    """DT-22 reabierta: una vista que devuelve `Response({"detalle"})` se salta el sobre RFC 9457."""
    datos = problema(cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get("/api/v1/informes/tecnico/"), 422)
    assert "maquina_id" in datos["detail"]


def test_informe_solo_para_roles_de_la_pyme(cliente_de, crear_usuario, pyme_a):
    r = cliente_de(crear_usuario(Rol.ADMINISTRADOR, None)).get("/api/v1/informes/tecnico/?maquina_id=1")
    assert r.status_code == 403
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_las_fechas_salen_en_utc_con_z(cliente_de, crear_usuario, pyme_a, maquina_a):
    """ADR 0016: RFC 3339 en UTC con `Z`; la zona del usuario se aplica al mostrar, no aquí."""
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.post("/api/v1/paros/", {"maquina": maquina_a.pk, "inicio": "2026-01-15T08:00:00-06:00",
                                        "tipo": "no_planificado", "causa": "Ruido"}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["inicio"] == "2026-01-15T14:00:00Z"
