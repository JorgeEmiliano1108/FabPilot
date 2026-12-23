"""P-U16 · R-05 Vigilante de la aplicación: panel operativo, altas y bitácora sin datos de negocio (A01, A09)."""
import pytest

from nucleo_comun.roles import Rol

BASE = "/api/observacion/v1/"


@pytest.fixture
def vigilante(crear_usuario, cliente_de):
    return cliente_de(crear_usuario(Rol.OPERADOR_PLATAFORMA, None, email="vigilante@prueba.mx"))


def test_solo_el_vigilante_ve_el_panel(vigilante, crear_usuario, cliente_de, pyme_a):
    assert vigilante.get(BASE + "componentes/").status_code == 200
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="dueno@prueba.mx")).get(BASE + "componentes/").status_code == 403
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="tecnico-panel@prueba.mx")).get(BASE + "componentes/").status_code == 403


def test_un_componente_sin_respuesta_dice_sin_datos_y_no_caido(vigilante, monkeypatch):
    import aplicaciones.observacion.servicio as servicio

    def sin_red(*args, **kwargs):
        raise OSError("sin red")

    monkeypatch.setattr(servicio.urllib.request, "urlopen", sin_red)
    estados = vigilante.get(BASE + "componentes/").json()["componentes"]
    assert all(c["estado"] == "sin_datos" for c in estados if c["nombre"] != "Base de datos")
    assert all(c["estado"] != "caido" for c in estados)


def test_el_vigilante_ve_eventos_recientes_y_enmascarados(vigilante):
    r = vigilante.get(BASE + "eventos/")
    assert r.status_code == 200
    eventos = r.json()["eventos"]
    assert isinstance(eventos, list)
    assert all(set(e) == {"componente", "nivel", "mensaje", "solicitud", "creado"} for e in eventos)
    assert "@" not in r.content.decode()


def test_el_vigilante_ve_trazas_y_conteo_por_estado(vigilante, pyme_a):
    from decimal import Decimal

    from aplicaciones.activos.models import Maquina
    from aplicaciones.alertas.models import Alerta, Diagnostico

    maquina = Maquina.objects.create(pyme=pyme_a, nombre="M trazas", umbral=Decimal("0.50"))
    alerta = Alerta.objects.create(pyme=maquina.pyme, maquina=maquina, puntaje=Decimal("0.80"), umbral=Decimal("0.50"))
    Diagnostico.objects.create(pyme=maquina.pyme, alerta=alerta, causa_probable="Revisar correo@ejemplo.mx", traza_id="traza-1")

    r = vigilante.get(BASE + "trazas/")
    assert r.status_code == 200
    datos = r.json()
    assert set(datos) == {"trazas", "resumen"}
    assert set(datos["resumen"]) == {"completo", "incompleto", "sin_evidencia_suficiente"}
    assert datos["trazas"][0]["traza"] == "traza-1"
    assert "@" not in r.content.decode()


def test_el_vigilante_puede_comprobar_un_componente_sin_escribir_datos(vigilante):
    r = vigilante.post(BASE + "comprobar/", {"componente": "Núcleo Django"}, format="json")
    assert r.status_code == 200
    assert r.json()["componente"] == "Núcleo Django"


def test_el_vigilante_puede_listar_usuarios_y_sin_campos_secretos(vigilante, crear_usuario, pyme_a):
    crear_usuario(Rol.TECNICO, pyme_a, email="dueno-listado@prueba.mx")
    crear_usuario(Rol.TECNICO, pyme_a, email="tecnico-listado@prueba.mx")

    respuesta = vigilante.get(BASE + "usuarios/")

    assert respuesta.status_code == 200
    usuarios = respuesta.json()["results"]
    correos = {u["correo"] for u in usuarios}
    assert {"vigilante@prueba.mx", "dueno-listado@prueba.mx", "tecnico-listado@prueba.mx"} <= correos
    assert all(set(u) == {"correo", "rol", "pyme", "activo", "ultimo_acceso"} for u in usuarios)
    assert "password" not in respuesta.content.decode()


def test_el_listado_de_usuarios_va_paginado(vigilante, crear_usuario, pyme_a):
    """DT-64: ninguna lista del núcleo devuelve la tabla entera."""
    for n in range(3):
        crear_usuario(Rol.TECNICO, pyme_a, email=f"t{n}@prueba.mx")

    cuerpo = vigilante.get(BASE + "usuarios/listado/?page_size=2").json()

    assert len(cuerpo["results"]) == 2 and cuerpo["count"] >= 4 and cuerpo["next"]


def test_el_vigilante_crea_pyme_usuario_y_maquina_con_bitacora(vigilante):
    pyme = vigilante.post(BASE + "pymes/", {"nombre": "PYME Nueva", "limite_monto": "1000.00"}, format="json")
    assert pyme.status_code == 201, pyme.content

    usuario = vigilante.post(BASE + "usuarios/", {
        "email": "nuevo@prueba.mx", "password": "Clave-segura-1234!", "nombre": "Ana López", "rol": "R-04", "pyme": pyme.json()["id"],
    }, format="json")
    assert usuario.status_code == 201, usuario.content
    assert "password" not in usuario.json()

    maquina = vigilante.post(BASE + "maquinas/", {
        "pyme": pyme.json()["id"], "nombre": "Prensa 9", "umbral": "0.70", "numero_serie": "SN-9",
    }, format="json")
    assert maquina.status_code == 201, maquina.content

    entradas = vigilante.get(BASE + "bitacora/").json()["entradas"]
    assert [e["accion"] for e in entradas][:3] == ["crear máquina", "crear usuario", "crear pyme"]


@pytest.mark.parametrize("rol, con_pyme", [(Rol.OPERADOR_PLATAFORMA, True), (Rol.TECNICO, False)])
def test_alta_de_usuario_con_rol_y_pyme_incoherentes_es_400(vigilante, pyme_a, rol, con_pyme):
    """DT-100: el CheckConstraint de la base no puede ser el primer validador (daría 500)."""
    cuerpo = {"email": f"incoherente-{rol}-{con_pyme}@prueba.mx", "password": "Clave-segura-1234!",
              "nombre": "Ana López", "rol": rol}
    if con_pyme:
        cuerpo["pyme"] = pyme_a.pk
    r = vigilante.post(BASE + "usuarios/", cuerpo, format="json")
    assert r.status_code == 400, r.content
    assert r["Content-Type"].startswith("application/problem+json")


def test_un_filtro_de_logs_invalido_es_400_en_problem_json(vigilante):
    r = vigilante.get(BASE + "logs/", {"nivel": "inventado"})
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


@pytest.mark.parametrize("limite", ["abc", -1, 0])
def test_el_limite_de_eventos_se_valida(vigilante, limite):
    r = vigilante.get(BASE + "eventos/", {"limite": limite})
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


@pytest.mark.parametrize("parametros", [
    {"desde": "no-es-fecha"},
    {"limite": "muchos"},
    {"limite": 0},
    {"offset": -1},
])
def test_otros_filtros_de_logs_invalidos_son_400_en_problem_json(vigilante, parametros):
    r = vigilante.get(BASE + "logs/", parametros)
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_la_bitacora_del_panel_no_expone_correos(vigilante):
    vigilante.post(BASE + "pymes/", {"nombre": "PYME Correo", "limite_monto": "1000.00"}, format="json")
    texto = vigilante.get(BASE + "bitacora/").content.decode()
    assert "@" not in texto
