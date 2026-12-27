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
LECTURA_DE_MAQUINAS = roles_que("Registrar máquinas y umbrales por API (RF-03, ADR 0038)", "Registrar un paro")
NOTIFICACIONES = ACCIONES["Ver notificaciones y mantenimiento sugerido (RF-12/RF-19)"]
LEER_NOTIFICACION = ACCIONES["Marcar notificación como leída"]
SINCRONIZAR_PAROS = ACCIONES["Registrar un paro sin conexión (solo Android) [propuesto]"]
IMPORTAR_PAROS = ACCIONES["Importar el historial de paros desde un archivo CSV [propuesto]"]
DECIDIR_BORRADORES = ACCIONES["Aprobar, editar o rechazar un borrador"]      # «editar» queda fuera de v0.1.0 (D-27): solo hay aprobar y rechazar

RUTAS: dict[str, dict] = {
    # Portal público del proyecto (ADR 0067): página fija, sin sesión ni datos de negocio.
    "": {"tipo": PUBLICA, "metodo": "GET", "url": "/"},
    "api/v1/salud": {"tipo": PUBLICA, "metodo": "GET", "url": "/api/v1/salud"},
    "api/v1/salud/": {"tipo": PUBLICA, "metodo": "GET", "url": "/api/v1/salud/"},
    # Acceso, refresco y cierre de sesión son públicos por diseño: el control es el bloqueo por intentos y el límite de ritmo (ADR 0008).
    "api/v1/auth/token/": {"tipo": PUBLICA, "metodo": "POST", "url": "/api/v1/auth/token/", "cuerpo": {}},
    "api/v1/auth/refresh/": {"tipo": PUBLICA, "metodo": "POST", "url": "/api/v1/auth/refresh/", "cuerpo": {}},
    "api/v1/auth/logout/": {"tipo": PUBLICA, "metodo": "POST", "url": "/api/v1/auth/logout/", "cuerpo": {}},
    # El perfil propio no es una acción de §6.1: cualquier persona autenticada (R-04 y R-05) puede ver quién es. No lleva identificadores.
    "api/v1/auth/yo/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/auth/yo/", "roles": frozenset(r.value for r in Rol)},
    "api/v1/^maquinas/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/maquinas/", "roles": LECTURA_DE_MAQUINAS},
    "api/v1/^maquinas/panel/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/maquinas/panel/", "roles": roles_que("Ver el panel de componentes por PYME")},
    # RF-10 reabierta en Ola 4: solo R-04 ve el tablero de indicadores (Matriz §6.1).
    "api/v1/mantenimiento/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/mantenimiento/", "roles": LECTURA_DE_MAQUINAS},
    "api/v1/tablero/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/tablero/", "roles": roles_que("Ver el tablero de indicadores")},
    "api/v1/hoy/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/hoy/", "roles": roles_que("Ver la cola Hoy (priorización)")},
    "api/v1/^maquinas/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/maquinas/{maquina}/", "roles": LECTURA_DE_MAQUINAS},
    "api/v1/maquinas/<int:maquina_id>/plan-de-mantenimiento/": {"tipo": ROL, "metodo": "GET",
        "url": "/api/v1/maquinas/999999/plan-de-mantenimiento/", "roles": LECTURA_DE_MAQUINAS},
    "api/v1/^paros/sincronizar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/paros/sincronizar/", "cuerpo": {"paros": []},
                                    "roles": SINCRONIZAR_PAROS},
    # La importación es multipart: la matriz prueba la puerta del rol (403 antes de leer el cuerpo); el comportamiento está en test_importar_paros.py.
    "api/v1/^paros/importar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/paros/importar/", "cuerpo": {}, "roles": IMPORTAR_PAROS},
    # Un id que no existe: la matriz prueba la puerta del rol, que se evalúa antes de buscar el borrador. Las decisiones en sí: test_decidir_borradores.py.
    "api/v1/^borradores/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/borradores/", "roles": DECIDIR_BORRADORES},
    "api/v1/^borradores/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/borradores/999999/", "roles": DECIDIR_BORRADORES},
    "api/v1/^borradores/(?P<pk>[^/.]+)/aprobar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/borradores/999999/aprobar/", "cuerpo": {},
                                                    "roles": DECIDIR_BORRADORES},
    "api/v1/^borradores/(?P<pk>[^/.]+)/rechazar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/borradores/999999/rechazar/", "cuerpo": {},
                                                     "roles": DECIDIR_BORRADORES},
    # API interna: solo tokens de servicio (ADR 0006). Ningún usuario humano, con cualquier rol, puede usarla.
    "api/interno/v1/alertas/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/alertas/", "cuerpo": {}},
    # ADR 0014/0055: SA-03 enumera máquinas y umbrales para el lote; ámbito de plataforma, sin PII.
    "api/interno/v1/maquinas/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/maquinas/"},
    "api/interno/v1/diagnosticos/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/diagnosticos/", "cuerpo": {}},
    "api/interno/v1/diagnosticos/progreso/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/diagnosticos/progreso/", "cuerpo": {}},
    "api/interno/v1/diagnosticos/reclamar/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/diagnosticos/reclamar/", "cuerpo": {}},
    "api/interno/v1/diagnosticos/liberar/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/diagnosticos/liberar/", "cuerpo": {"diagnostico_id": 999999}},
    "api/interno/v1/conocimiento/buscar/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/conocimiento/buscar/", "cuerpo": {}},
    "api/interno/v1/paros/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/paros/?maquina_id=999999"},
    "api/interno/v1/repuestos/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/repuestos/"},
    "api/interno/v1/fichas/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/fichas/?marca=Haas&modelo=VF-2"},
    "api/interno/v1/borradores/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/borradores/", "cuerpo": {}},
    "api/interno/v1/personas/": {"tipo": SERVICIO, "metodo": "GET", "url": "/api/interno/v1/personas/"},
    "api/interno/v1/logs/": {"tipo": SERVICIO, "metodo": "POST", "url": "/api/interno/v1/logs/",
                             "cuerpo": {"eventos": []}},
    # Panel del Administrador (R-05): fuera de la PYME, con denegación explícita para los otros roles.
    "api/observacion/v1/componentes/": {"tipo": ROL, "metodo": "GET", "url": "/api/observacion/v1/componentes/",
                                        "roles": frozenset({"R-05"})},
    "api/observacion/v1/bitacora/": {"tipo": ROL, "metodo": "GET", "url": "/api/observacion/v1/bitacora/",
                                     "roles": frozenset({"R-05"})},
    "api/observacion/v1/pymes/": {"tipo": ROL, "metodo": "POST", "url": "/api/observacion/v1/pymes/",
                                  "cuerpo": {"nombre": "Matriz", "limite_monto": "100.00"}, "roles": frozenset({"R-05"})},
    "api/observacion/v1/usuarios/": {"tipo": ROL, "metodo": "POST", "url": "/api/observacion/v1/usuarios/",
                                     "cuerpo": {}, "roles": frozenset({"R-05"})},
    "api/observacion/v1/usuarios/listado/": {"tipo": ROL, "metodo": "GET", "url": "/api/observacion/v1/usuarios/listado/",
                                             "roles": frozenset({"R-05"})},
    "api/observacion/v1/usuarios/<int:pk>/estado/": {"tipo": ROL, "metodo": "POST", "url": "/api/observacion/v1/usuarios/999999/estado/",
                                                    "cuerpo": {"activo": False}, "roles": roles_que("Desactivar, reactivar y restablecer cuentas")},
    "api/observacion/v1/usuarios/<int:pk>/clave/": {"tipo": ROL, "metodo": "POST", "url": "/api/observacion/v1/usuarios/999999/clave/",
                                                   "cuerpo": {}, "roles": roles_que("Desactivar, reactivar y restablecer cuentas")},
    "api/observacion/v1/eventos/": {"tipo": ROL, "metodo": "GET", "url": "/api/observacion/v1/eventos/",
                                     "roles": frozenset({"R-05"})},
    "api/observacion/v1/trazas/": {"tipo": ROL, "metodo": "GET", "url": "/api/observacion/v1/trazas/",
                                    "roles": frozenset({"R-05"})},
    "api/observacion/v1/logs/": {"tipo": ROL, "metodo": "GET", "url": "/api/observacion/v1/logs/",
                                 "roles": roles_que("Ver el panel operativo de la aplicación")},
    "api/observacion/v1/comprobar/": {"tipo": ROL, "metodo": "POST", "url": "/api/observacion/v1/comprobar/",
                                       "cuerpo": {"componente": "Núcleo Django"}, "roles": frozenset({"R-05"})},
    "api/observacion/v1/maquinas/": {"tipo": ROL, "metodo": "POST", "url": "/api/observacion/v1/maquinas/",
                                     "cuerpo": {}, "roles": frozenset({"R-05"})},
    # Alcance final del MVP (T16/T17): observabilidad, panel, bitácora técnica e informe.
    "api/v1/^paros/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/paros/", "roles": roles_que("Consultar historial de una máquina (RF-21)")},
    "api/v1/^paros/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/paros/999999/", "roles": roles_que("Registrar un paro")},
    # RF-05: cerrar un paro abierto lo puede hacer quien lo registra; corregir uno cerrado, solo R-04.
    "api/v1/^paros/(?P<pk>[^/.]+)/cerrar/$": {"tipo": ROL, "metodo": "PATCH", "url": "/api/v1/paros/999999/cerrar/",
                                              "cuerpo": {"fin": "2026-11-30T12:00:00Z"}, "roles": roles_que("Registrar un paro")},
    "api/v1/^paros/(?P<pk>[^/.]+)/corregir/$": {"tipo": ROL, "metodo": "PATCH", "url": "/api/v1/paros/999999/corregir/",
                                                "cuerpo": {"causa": "Corrección"}, "roles": roles_que("Corregir un paro ya cerrado")},
    # Matriz §3.3: confirmar un paro con reloj desfasado es la misma autoridad que corregirlo (R-04).
    "api/v1/^paros/(?P<pk>[^/.]+)/revisar/$": {"tipo": ROL, "metodo": "PATCH", "url": "/api/v1/paros/999999/revisar/",
                                               "cuerpo": {}, "roles": roles_que("Corregir un paro ya cerrado")},
    "api/v1/^alertas/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/alertas/", "roles": roles_que("Ver alertas y diagnósticos")},
    "api/v1/^diagnosticos/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/diagnosticos/", "roles": roles_que("Ver alertas y diagnósticos")},
    # Bandeja de notificaciones: acciones explícitas en Matriz §6.1 (RF-12/RF-19).
    "api/v1/^notificaciones/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/notificaciones/",
                                 "roles": NOTIFICACIONES},
    "api/v1/^notificaciones/sin-leer/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/notificaciones/sin-leer/",
                                          "roles": NOTIFICACIONES},
    "api/v1/^notificaciones/(?P<pk>[^/.]+)/leer/$": {"tipo": ROL, "metodo": "POST",
                                                     "url": "/api/v1/notificaciones/999999/leer/", "cuerpo": {},
                                                     "roles": LEER_NOTIFICACION},
    "api/v1/^notificaciones/leer-todas/$": {"tipo": ROL, "metodo": "POST",
                                              "url": "/api/v1/notificaciones/leer-todas/", "cuerpo": {},
                                              "roles": LEER_NOTIFICACION},
    "api/v1/^bitacora/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/bitacora/", "cuerpo": {},
                           "roles": roles_que("Escribir bitácora técnica por máquina (RF-20)")},
    "api/v1/^componentes/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/componentes/", "roles": roles_que("Ver el panel de componentes por PYME")},
    "api/v1/^repuestos/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/repuestos/", "roles": roles_que("Ver el panel de componentes por PYME")},
    "api/v1/^fichas-modelo/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/fichas-modelo/", "roles": roles_que("Ver el panel de componentes por PYME")},
    "api/v1/informes/tecnico/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/informes/tecnico/?maquina_id=999999",
                                 "roles": roles_que("Generar y descargar informe técnico (RF-22)")},
    "api/v1/^alertas/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/alertas/999999/", "roles": roles_que("Ver alertas y diagnósticos")},
    "api/v1/^diagnosticos/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/diagnosticos/999999/", "roles": roles_que("Ver alertas y diagnósticos")},
    "api/v1/^componentes/(?P<pk>[^/.]+)/$": {
        "tipo": ROL, "metodo": "GET", "url": "/api/v1/componentes/999999/",
        "roles": roles_que("Ver el panel de componentes por PYME"),
        "metodos": {"GET": roles_que("Ver el panel de componentes por PYME"),
                    "PUT": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)"),
                    "PATCH": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    },
    "api/v1/^repuestos/(?P<pk>[^/.]+)/$": {
        "tipo": ROL, "metodo": "GET", "url": "/api/v1/repuestos/999999/",
        "roles": roles_que("Ver el panel de componentes por PYME"),
        "metodos": {"GET": roles_que("Ver el panel de componentes por PYME"),
                    "PUT": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)"),
                    "PATCH": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    },
    "api/v1/^fichas-modelo/(?P<pk>[^/.]+)/$": {
        "tipo": ROL, "metodo": "GET", "url": "/api/v1/fichas-modelo/999999/",
        "roles": roles_que("Ver el panel de componentes por PYME"),
        "metodos": {"GET": roles_que("Ver el panel de componentes por PYME"),
                    "PUT": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)"),
                    "PATCH": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    },
    "api/v1/^componentes/(?P<pk>[^/.]+)/desactivar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/componentes/999999/desactivar/",
                                                        "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^repuestos/(?P<pk>[^/.]+)/desactivar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/repuestos/999999/desactivar/",
                                                       "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^fichas-modelo/(?P<pk>[^/.]+)/desactivar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/fichas-modelo/999999/desactivar/",
                                                           "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^manuales/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/manuales/", "cuerpo": {},
                            "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^manuales/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/manuales/999999/",
                                            "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^manuales/(?P<pk>[^/.]+)/aprobar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/manuales/999999/aprobar/", "cuerpo": {},
                                                    "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^manuales/(?P<pk>[^/.]+)/rechazar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/manuales/999999/rechazar/", "cuerpo": {},
                                                     "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^ingestas/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/ingestas/", "cuerpo": {},
                            "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^ingestas/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/ingestas/999999/",
                                           "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^ingestas/(?P<pk>[^/.]+)/vista-previa/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/ingestas/999999/vista-previa/",
                                                        "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^ingestas/(?P<pk>[^/.]+)/tareas/$": {"tipo": ROL, "metodo": "PATCH", "url": "/api/v1/ingestas/999999/tareas/", "cuerpo": {"tareas": []},
                                                  "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^ingestas/(?P<pk>[^/.]+)/consultar/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/ingestas/999999/consultar/", "cuerpo": {"pregunta": "aceite"},
                                                     "roles": roles_que("Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)")},
    "api/v1/^conversaciones/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/conversaciones/", "roles": NOTIFICACIONES},
    "api/v1/^conversaciones/(?P<pk>[^/.]+)/$": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/conversaciones/999999/", "roles": NOTIFICACIONES},
    "api/v1/^conversaciones/(?P<pk>[^/.]+)/mensajes/$": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/conversaciones/999999/mensajes/",
        "cuerpo": {"contexto_tipo": "alerta", "contexto_id": 1, "pregunta": "aceite"}, "roles": NOTIFICACIONES},
    "api/v1/feedback/": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/feedback/",
        "cuerpo": {"tipo": "utilidad", "referencia_id": 999999, "valor": "util"}, "roles": NOTIFICACIONES},
    "api/v1/metricas/calidad/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/metricas/calidad/", "roles": DECIDIR_BORRADORES},
    "api/v1/borradores/<int:borrador_id>/pago/": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/borradores/999999/pago/", "cuerpo": {}, "roles": DECIDIR_BORRADORES},
    "api/v1/pagos/<int:pago_id>/": {"tipo": ROL, "metodo": "GET", "url": "/api/v1/pagos/999999/", "roles": DECIDIR_BORRADORES},
    "api/v1/recomendaciones/": {"tipo": ROL, "metodo": "POST", "url": "/api/v1/recomendaciones/", "cuerpo": {},
                               "roles": roles_que("Enviar una recomendación al Buzón (RF-35)")},
    "api/observacion/v1/recomendaciones/": {"tipo": ROL, "metodo": "GET", "url": "/api/observacion/v1/recomendaciones/",
                                            "roles": roles_que("Leer el Buzón de recomendaciones de todas las PYMES (RF-35, ADR 0064)")},
    "api/webhooks/stripe/": {"tipo": PUBLICA, "metodo": "POST", "url": "/api/webhooks/stripe/", "cuerpo": {}},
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


# DT-36: cobertura por ACCIÓN de §6.1, no solo por ruta. Una acción nueva en la Matriz obliga a
# declarar aquí su ruta o su exclusión; si no, esta prueba falla aunque todas las rutas estén clasificadas.
ACCIONES_CON_RUTA = {
    "Crear una PYME (empresa)": ["api/observacion/v1/pymes/"],
    "Gestionar usuarios de su PYME": ["api/observacion/v1/usuarios/", "api/observacion/v1/usuarios/listado/"],
    "Registrar máquinas y umbrales por API (RF-03, ADR 0038)": ["api/v1/^maquinas/$"],
    "Registrar catálogo (componentes y repuestos)": ["api/v1/^componentes/$", "api/v1/^repuestos/$", "api/v1/^fichas-modelo/$"],
    "Registrar un paro": ["api/v1/^paros/$"],
    "Registrar un paro sin conexión (solo Android) [propuesto]": ["api/v1/^paros/sincronizar/$"],
    "Corregir un paro ya cerrado": ["api/v1/^paros/(?P<pk>[^/.]+)/corregir/$",
                                    "api/v1/^paros/(?P<pk>[^/.]+)/revisar/$"],
    "Importar el historial de paros desde un archivo CSV [propuesto]": ["api/v1/^paros/importar/$"],
    "Ver alertas y diagnósticos": ["api/v1/^alertas/$", "api/v1/^diagnosticos/$"],
    "Ver notificaciones y mantenimiento sugerido (RF-12/RF-19)": ["api/v1/^notificaciones/$", "api/v1/^notificaciones/sin-leer/$"],
    "Marcar notificación como leída": ["api/v1/^notificaciones/(?P<pk>[^/.]+)/leer/$",
                                       "api/v1/^notificaciones/leer-todas/$"],
    "Aprobar, editar o rechazar un borrador": ["api/v1/^borradores/$", "api/v1/^borradores/(?P<pk>[^/.]+)/aprobar/$",
                                               "api/v1/^borradores/(?P<pk>[^/.]+)/rechazar/$"],
    "Ver el tablero de indicadores": ["api/v1/tablero/"],
    "Ver la cola Hoy (priorización)": ["api/v1/hoy/"],
    "Leer la bitácora de auditoría": ["api/v1/^bitacora/$"],
    "Escribir bitácora técnica por máquina (RF-20)": ["api/v1/^bitacora/$"],
    "Consultar historial de una máquina (RF-21)": ["api/v1/^paros/$"],
    "Generar y descargar informe técnico (RF-22)": ["api/v1/informes/tecnico/"],
    "Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)": [
        "api/v1/^componentes/$", "api/v1/^componentes/(?P<pk>[^/.]+)/$", "api/v1/^componentes/(?P<pk>[^/.]+)/desactivar/$",
        "api/v1/^repuestos/$", "api/v1/^repuestos/(?P<pk>[^/.]+)/$", "api/v1/^repuestos/(?P<pk>[^/.]+)/desactivar/$",
        "api/v1/^fichas-modelo/$", "api/v1/^fichas-modelo/(?P<pk>[^/.]+)/$", "api/v1/^fichas-modelo/(?P<pk>[^/.]+)/desactivar/$",
    ],
    "Ver el panel de componentes por PYME": ["api/v1/^maquinas/panel/$", "api/v1/^componentes/$",
                                             "api/v1/^repuestos/$", "api/v1/^fichas-modelo/$"],
    "Ver datos de negocio de cualquier PYME": None,
    "Ver el panel operativo de la aplicación": ["api/observacion/v1/comprobar/", "api/observacion/v1/eventos/",
                                               "api/observacion/v1/logs/"],
    "Crear usuarios y PYMES de la plataforma": ["api/observacion/v1/pymes/", "api/observacion/v1/usuarios/"],
    "Desactivar, reactivar y restablecer cuentas": ["api/observacion/v1/usuarios/<int:pk>/estado/",
                                                     "api/observacion/v1/usuarios/<int:pk>/clave/"],
    "Registrar máquinas de cualquier PYME (alta del Administrador)": ["api/observacion/v1/maquinas/"],
    "Leer la bitácora de la plataforma": ["api/observacion/v1/bitacora/"],
    "Ver la interfaz del técnico en modo solo lectura": None,
    "Enviar una recomendación al Buzón (RF-35)": ["api/v1/recomendaciones/"],
    "Leer el Buzón de recomendaciones de todas las PYMES (RF-35, ADR 0064)": ["api/observacion/v1/recomendaciones/"],
}

FUERA_DE_ALCANCE = {
    "Ver datos de negocio de cualquier PYME": "ningún rol lo permite: la denegación es la prueba, no un endpoint",
    "Ver la interfaz del técnico en modo solo lectura": "capacidad de la app, no un endpoint de la API",
}


def test_los_roles_de_la_matriz_son_los_del_codigo():
    assert set(ROLES) == {r.value for r in Rol}, "las columnas de §6.1 y el enum Rol no coinciden"


def test_toda_accion_de_la_matriz_tiene_prueba_o_exclusion():
    sin_clasificar = sorted(set(ACCIONES) - set(ACCIONES_CON_RUTA))
    assert not sin_clasificar, f"acciones sin ruta ni exclusión: {sin_clasificar}"
    for accion, rutas in ACCIONES_CON_RUTA.items():
        if rutas is None:
            assert accion in FUERA_DE_ALCANCE, f"{accion} excluida sin motivo"
        else:
            for ruta in rutas:
                assert ruta in RUTAS, f"{accion}: la ruta {ruta} no está en la matriz de denegación"


def test_toda_ruta_esta_clasificada():
    faltan = sin_clasificar(get_resolver().url_patterns, RUTAS)
    assert not faltan, f"rutas sin clasificar en RUTAS (decide quién puede usarlas, Matriz §6.1): {faltan}"


def test_no_quedan_entradas_de_rutas_que_ya_no_existen():
    assert not (set(RUTAS) - set(rutas(get_resolver().url_patterns)))


def test_una_ruta_nueva_sin_clasificar_hace_fallar_el_control():
    patrones = list(get_resolver().url_patterns) + [path("api/v1/nueva/", lambda r: None)]
    assert "api/v1/nueva/" in sin_clasificar(patrones, RUTAS)


def test_los_verbos_de_escritura_del_catalogo_estan_clasificados():
    """PUT y PATCH existen en los viewsets (UpdateModelMixin) y hoy no tienen denegación probada."""
    for ruta in ("api/v1/^componentes/(?P<pk>[^/.]+)/$", "api/v1/^repuestos/(?P<pk>[^/.]+)/$"):
        assert {"PUT", "PATCH"} <= set(RUTAS[ruta].get("metodos", {}))


def llamar(cliente, ruta, maquina, metodo=None):
    r = RUTAS[ruta]
    metodo = metodo or r["metodo"]
    url = r["url"].format(maquina=maquina.pk)
    if metodo == "GET":
        return cliente.get(url)
    if metodo == "PATCH":
        return cliente.patch(url, r.get("cuerpo"), format="json")
    if metodo == "PUT":
        return cliente.put(url, r.get("cuerpo"), format="json")
    return cliente.post(url, r.get("cuerpo"), format="json")


def con_rol(rol, crear_usuario, cliente_de, pyme):
    """R-05 no pertenece a ninguna PYME (Matriz §6.1)."""
    return cliente_de(crear_usuario(rol, None if rol == Rol.ADMINISTRADOR else pyme))


POR_ROL = [k for k, v in RUTAS.items() if v["tipo"] == ROL]


def pares():
    """(ruta, verbo) de cada entrada; las rutas con varios verbos declaran `metodos`."""
    for k, v in RUTAS.items():
        if "metodos" in v:
            for metodo in v["metodos"]:
                yield k, metodo
        else:
            yield k, v["metodo"]


def roles_de(ruta, metodo):
    r = RUTAS[ruta]
    return r.get("metodos", {}).get(metodo, r.get("roles", frozenset()))


@pytest.mark.parametrize("ruta,metodo", [(k, m) for k, m in pares() if RUTAS[k]["tipo"] == ROL])
def test_sin_credenciales_toda_ruta_por_rol_es_401(ruta, metodo, db, maquina_a):
    assert llamar(APIClient(), ruta, maquina_a, metodo).status_code == 401


@pytest.mark.parametrize("ruta,metodo,rol", [(k, m, r) for k, m in pares() if RUTAS[k]["tipo"] == ROL for r in Rol],
                         ids=lambda x: x.value if isinstance(x, Rol) else x)
def test_matriz_de_denegacion_por_ruta_y_rol(ruta, metodo, rol, crear_usuario, cliente_de, pyme_a, maquina_a):
    codigo = llamar(con_rol(rol, crear_usuario, cliente_de, pyme_a), ruta, maquina_a, metodo).status_code
    if rol.value in roles_de(ruta, metodo):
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
