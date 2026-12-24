# Auditoría de roles, código y registros (2026-12-24)

Alcance: permisos de los dos roles en servidor y app, tareas programadas, registros de la pila local y despliegue de la demo. Decisión de roles: ADR 0068.

## Corregido, con su prueba

| Hallazgo | Efecto | Prueba |
|---|---|---|
| `ms-prediccion.timer` esperaba a un servicio y cerraba un ciclo; systemd lo descartaba al arrancar | El riesgo dejaba de evaluarse cada 15 minutos | `pruebas/seguridad/orden_de_arranque.sh` |
| Las tareas diarias arrancaban antes de que la base estuviera sana | El respaldo del 24-dic no se hizo | la misma |
| El alta de usuarios no permitía elegir empresa | El Administrador no podía crear un Técnico desde la app (400) | `app/test/funciones/panel/panel_del_administrador_test.dart` |
| La contraseña del alta se veía al escribirla y el rol se tecleaba | Exposición y errores | la misma |
| Las ejecuciones del Asistente mostraban al R-05 la causa probable de cualquier PYME | Dato de negocio fuera de su PYME (A01) | `nucleo/tests/test_panel_del_administrador.py` |
| La Matriz §6.1 daba al Técnico el alta de usuarios, que solo existe para R-05 | Documento y código se contradecían | `nucleo/tests/test_matriz_de_denegacion.py` |
| `bitacora.0006` fallaba cuando migra `svc_django` | Render no desplegaba desde el 8-dic | `pruebas/render/arranque_como_render.sh` |
| Con una base nueva, el arranque avisaba y no sembraba la demo | Demo sin cuentas al caducar la base | `nucleo/tests/test_limpiar_demo.py` |

## Registros revisados

- **Contenedores (72 h):** sin errores de aplicación. `Control server error` de gunicorn y `the database system is starting up` son del arranque.
- **Tabla de logs:** cinco errores 500 y seis 409 del 19-dic, sin repetirse. Dos `outbox_worker_fallido` del 23-dic coinciden con el reinicio del núcleo; el proceso reintenta solo.
- **401 y 403 del 23-dic:** los generan las pruebas de la pila viva.

## Abierto

- **DT-135:** el Administrador crea cuentas, pero no puede desactivarlas ni restablecer una contraseña desde la app.
- **DT-136:** dos evidencias publicaron la clave de la demo de noviembre y diciembre. Se retiró del texto, pero sigue en el historial de Git: hay que cambiarla en Render.
- No se probó en un teléfono ni contra Render.
