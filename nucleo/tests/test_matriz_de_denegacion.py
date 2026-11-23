"""PL-14a / DT-36 / RNF-03 / P-S10 (A01:2025, API5:2023): matriz de denegación sobre los endpoints que existen, derivada de la Matriz §6.1.

Cada ruta de la API debe estar clasificada en `RUTAS`: pública (sin autenticación por diseño), de servicio (solo tokens de servicio) o por
rol (con las acciones de §6.1 que la gobiernan). Una ruta nueva sin clasificar hace fallar `test_toda_ruta_esta_clasificada`, así que nadie
puede publicar un endpoint sin decidir quién puede usarlo. Los roles permitidos salen de `matriz_de_acceso.py`, generado desde la Matriz;
`pruebas/permisos/generar_matriz_de_acceso.py --comprobar` falla si se separan."""
import pytest
from django.urls import get_resolver, path
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.matriz_de_acceso import ACCIONES, ROLES

PUBLICA, SERVICIO, ROL = "publica", "servicio", "rol"



def roles_que(*acciones):
    """Unión de los roles que §6.1 permite en esas acciones."""
    return frozenset().union(*(ACCIONES[a] for a in acciones))


# [Supuesto] §6.1 no lista «ver máquinas»: lo ve quien registra máquinas o paros (R-04 la lee por la caché sin conexión, RF-13, §6.5).
LECTURA_DE_MAQUINAS = roles_que("Registrar máquinas, umbrales y catálogo", "Registrar un paro")
SINCRONIZAR_PAROS = ACCIONES["Registrar un paro sin conexión (solo Android) [propuesto]"]
IMPORTAR_PAROS = ACCIONES["Importar el historial de paros desde un archivo CSV [propuesto]"]
DECIDIR_BORRADORES = ACCIONES["Aprobar, editar o rechazar un borrador"]      # «editar» queda fuera de v0.1.0 (D-27): solo hay aprobar y rechazar
VER_ALERTAS = ACCIONES["Ver alertas y diagnósticos"]
LEER_PAROS = roles_que("Registrar un paro", "Corregir un paro ya cerrado")
VER_TABLERO = ACCIONES["Ver el tablero de indicadores"]
VER_NOTIFICACIONES = frozenset(["R-01"])   # DESIGN P7: solo Administrador (RF-12)

RUTAS: dict[str, dict] = {
    "api/v1/salud": {"tipo": PUBLICA, "metodo": "GET", "url": "/api/v1/salud"},
    # Acceso, refresco y cierre de sesión son públicos por diseño: el control es el bloqueo por intentos y el límite de ritmo (ADR 0008).
    "api/v1/auth/token/": {"tipo": PUBLICA, "metodo": "POST", "url": "/api/v1/auth/token/", "cuerpo": {}},
    "api/v1/auth/refresh/": {"tipo": PUBLICA, "metodo": "POST", "url": "/api/v1/auth/refresh/", "cuerpo": {}},
    "api/v1/auth/logout/": {"tipo": PUBLICA, "metodo": "POST", "url": "/api/v1/auth/logout/", "cuerpo": {}},
    # El perfil propio no es una acción de §6.1: cualquier persona autenticada (R-01 a R-05) puede ver quién es. No lleva identificadores.
    "api/v1/auth/yo/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/auth/yo/", "roles": frozenset(r.value for r in Rol)},
    "api/v1/^maquinas/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/maquinas/", "roles": LECTURA_DE_MAQUINAS},
    "api/v1/^maquinas/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/maquinas/{maquina}/", "roles": LECTURA_DE_MAQUINAS},
    "api/v1/^paros/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/paros/", "roles": LEER_PAROS},
    "api/v1/^paros/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/paros/{maquina}/", "roles": LEER_PAROS},
    "api/v1/^alertas/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/alertas/", "roles": VER_ALERTAS},
    "api/v1/^alertas/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/alertas/{maquina}/", "roles": VER_ALERTAS},
    "api/v1/^borradores/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/borradores/", "roles": DECIDIR_BORRADORES},
    "api/v1/^borradores/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/borradores/{maquina}/", "roles": DECIDIR_BORRADORES},
    "api/v1/^tablero/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/tablero/", "roles": VER_TABLERO},
    "api/v1/^notificaciones/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/notificaciones/", "roles": VER_NOTIFICACIONES},
    "api/v1/^notificaciones/(?P<pk>[^/.]+)/leer/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/notificaciones/999999/leer/", "cuerpo": {}, "roles": VER_NOTIFICACIONES},
    "api/v1/^notificaciones/leer-todas/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/notificaciones/leer-todas/", "cuerpo": {}, "roles": VER_NOTIFICACIONES},
    "api/v1/^paros/sincronizar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/paros/sincronizar/", "cuerpo": {"paros": []},
                                    "roles": SINCRONIZAR_PAROS},
    # La importación es multipart: la matriz prueba la puerta del rol (403 antes de leer el cuerpo); el comportamiento está en test_importar_paros.py.
    "api/v1/^paros/importar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/paros/importar/", "cuerpo": {}, "roles": IMPORTAR_PAROS},
    # Un id que no existe: la matriz prueba la puerta del rol, que se evalúa antes de buscar el borrador. Las decisiones en sí: test_decidir_borradores.py.
    "api/v1/^borradores/(?P<pk>[^/.]+)/aprobar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/borradores/999999/aprobar/", "cuerpo": {},
                                                    "roles": DECIDIR_BORRADORES},
    "api/v1/^borradores/(?P<pk>[^/.]+)/rechazar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/borradores/999999/rechazar/", "cuerpo": {},
                                                     "roles": DECIDIR_BORRADORES},
    # API interna: solo tokens de servicio (ADR 0006). Ningún usuario humano, con cualquier rol, puede usarla.
    "api/interno/v1/alertas/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/alertas/", "cuerpo": {}},
    # F-5 y S9: T-03/T-04/T-05/T-06, solo SA-02 con su PYME y alcance (Matriz §6.2/§6.3); ningún usuario humano puede usarlas.
    "api/interno/v1/paros/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/paros/"},
    "api/interno/v1/repuestos/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/repuestos/"},
    "api/interno/v1/borradores/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/borradores/", "cuerpo": {}},
    "api/interno/v1/perfil/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/perfil/"},
}


def rutas(patrones, prefijo=""):
    """Todas las rutas del resolvedor, como texto (por ejemplo `api/v1/^maquinas/$`)."""
    for p in patrones:
        if hasattr(p, "url_patterns"):
            yield from rutas(p.url_patterns, prefijo + str(p.pattern))
        else:
            yield prefijo + str(p.pattern)


def sin_clasificar(patrones, tabla):
    return sorted(set(rutas(patrones)) - set(tabla))


def test_los_roles_de_la_matriz_son_los_del_codigo():
    assert set(ROLES) == {r.value for r in Rol}, "las columnas de §6.1 y el enum Rol no coinciden"


def test_toda_ruta_esta_clasificada():
    faltan = sin_clasificar(get_resolver().url_patterns, RUTAS)
    assert not faltan, f"rutas sin clasificar en RUTAS (decide quién puede usarlas, Matriz §6.1): {faltan}"


def test_no_quedan_entradas_de_rutas_que_ya_no_existen():
    assert not (set(RUTAS) - set(rutas(get_resolver().url_patterns)))


def test_una_ruta_nueva_sin_clasificar_hace_fallar_el_control():
    patrones = list(get_resolver().url_patterns) + [path("api/v1/nueva/", lambda r: None)]
    assert "api/v1/nueva/" in sin_clasificar(patrones, RUTAS)


def llamar(cliente, ruta, maquina):
    r = RUTAS[ruta]
    url = r["url"].format(maquina=maquina.pk)
    return cliente.get(url) if r["metodo"] == "GET" else cliente.post(url, r.get("cuerpo"), format="json")


def con_rol(rol, crear_usuario, cliente_de, pyme):
    """R-05 no pertenece a ninguna PYME (Matriz §6.1)."""
    return cliente_de(crear_usuario(rol, None if rol == Rol.OPERADOR_PLATAFORMA else pyme))


POR_ROL = [k for k, v in RUTAS.items() if v["tipo"] == ROL]


@pytest.mark.parametrize("ruta", POR_ROL)
def test_sin_credenciales_toda_ruta_por_rol_es_401(ruta, db, maquina_a):
    assert llamar(APIClient(), ruta, maquina_a).status_code == 401


@pytest.mark.parametrize("ruta,rol", [(k, r) for k in POR_ROL for r in Rol], ids=lambda x: x.value if isinstance(x, Rol) else x)
def test_matriz_de_denegacion_por_ruta_y_rol(ruta, rol, crear_usuario, cliente_de, pyme_a, maquina_a):
    codigo = llamar(con_rol(rol, crear_usuario, cliente_de, pyme_a), ruta, maquina_a).status_code
    if rol.value in RUTAS[ruta]["roles"]:
        assert codigo not in (401, 403), f"{rol.value} debería poder usar {ruta} según §6.1, pero recibió {codigo}"
    else:
        assert codigo == 403, f"{rol.value} no debería poder usar {ruta} según §6.1, pero recibió {codigo}"


@pytest.mark.parametrize("ruta", [k for k, v in RUTAS.items() if v["tipo"] == SERVICIO])
def test_la_api_interna_solo_admite_tokens_de_servicio(ruta, db, maquina_a, crear_usuario, cliente_de, pyme_a):
    assert llamar(APIClient(), ruta, maquina_a).status_code == 401
    for rol in Rol:
        assert llamar(con_rol(rol, crear_usuario, cliente_de, pyme_a), ruta, maquina_a).status_code == 401, rol


@pytest.mark.parametrize("ruta", [k for k, v in RUTAS.items() if v["tipo"] == PUBLICA])
def test_las_rutas_publicas_no_piden_credenciales(ruta, db, maquina_a):
    assert llamar(APIClient(), ruta, maquina_a).status_code not in (401, 403)


# DT-36 / P-S10: toda acción de la Matriz §6.1 tiene una prueba. Si ya hay ruta, la de denegación de arriba la cubre;
# si no la hay, se declara explícitamente como pendiente de endpoint para que la brecha sea visible y no silenciosa.
ACCIONES_SIN_ENDPOINT = {
    "Crear una PYME (empresa)",
    "Gestionar usuarios de su PYME",
    "Corregir un paro ya cerrado",
    "Leer la bitácora de auditoría",
    "Ver datos de negocio de cualquier PYME",   # prohibida a todos: se verifica con P-S02 (aislamiento), no con una ruta
}


def test_toda_accion_de_la_matriz_tiene_endpoint_o_esta_declarada():
    acciones_con_endpoint = {
        "Registrar máquinas, umbrales y catálogo",
        "Registrar un paro",
        "Registrar un paro sin conexión (solo Android) [propuesto]",
        "Importar el historial de paros desde un archivo CSV [propuesto]",
        "Ver alertas y diagnósticos",
        "Aprobar, editar o rechazar un borrador",
        "Ver el tablero de indicadores",
    }
    assert set(ACCIONES) == acciones_con_endpoint | ACCIONES_SIN_ENDPOINT


@pytest.mark.parametrize("accion", sorted(ACCIONES_SIN_ENDPOINT))
def test_las_acciones_sin_endpoint_no_estan_expuestas_por_una_ruta(accion):
    """Las acciones declaradas como pendientes no tienen ruta pública que las exponga: no se puede actuar sin endpoint."""
    from django.urls import get_resolver
    rutas_actuales = " ".join(rutas(get_resolver().url_patterns)).lower()
    fragmentos = {
        "Crear una PYME (empresa)": ("pymes",),
        "Gestionar usuarios de su PYME": ("usuarios", "cuentas/"),
        "Corregir un paro ya cerrado": ("corregir",),
        "Leer la bitácora de auditoría": ("bitacora",),
        "Ver datos de negocio de cualquier PYME": ("datos-de-negocio", "otras-pymes"),
    }
    for fragmento in fragmentos[accion]:
        assert fragmento not in rutas_actuales, f"{accion} pareciera tener una ruta ({fragmento}) sin prueba de denegación"
