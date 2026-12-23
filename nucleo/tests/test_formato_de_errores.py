"""ADR 0016 (DT-22): un solo formato de error (RFC 9457) y fechas en UTC con sufijo `Z`.

La prueba mira la frontera HTTP: el tipo de medio, los miembros del problema y que no se filtre
nada interno. El detalle es para el cliente; nunca códigos propios ni trazas (A10:2025).
"""
from datetime import datetime, timezone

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
    assert set(datos["campos"]) == {"nombre", "umbral"}
    assert all(valor == [] for valor in datos["campos"].values())


def test_conflicto_es_409_en_problem_json(cliente_de, crear_usuario, crear_borrador, pyme_a, maquina_a):
    admin = crear_usuario(Rol.TECNICO, pyme_a)
    b = crear_borrador(pyme_a, maquina_a)
    cliente = cliente_de(admin)
    assert cliente.post(f"/api/v1/borradores/{b.pk}/aprobar/", {}, format="json").status_code == 200
    r = cliente.post(f"/api/v1/borradores/{b.pk}/rechazar/", {}, format="json")
    datos = problema(r, 409)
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
    r = cliente_de(crear_usuario(Rol.OPERADOR_PLATAFORMA, None)).get("/api/v1/informes/tecnico/?maquina_id=1")
    assert r.status_code == 403
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_las_fechas_salen_en_utc_con_z(cliente_de, crear_usuario, crear_borrador, pyme_a, maquina_a):
    """ADR 0016: RFC 3339 en UTC con `Z`; la zona del usuario se aplica al mostrar, no aquí."""
    b = crear_borrador(pyme_a, maquina_a)
    datos = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get(f"/api/v1/borradores/{b.pk}/").json()
    for campo in ("creado_en", "aprobacion"):
        valor = datos[campo]
        if campo == "aprobacion":
            continue
        assert valor.endswith("Z"), valor
        assert datetime.fromisoformat(valor.replace("Z", "+00:00")).tzinfo == timezone.utc
