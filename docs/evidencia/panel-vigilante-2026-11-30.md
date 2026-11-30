# Evidencia del panel del Vigilante de la aplicación (30-nov-2026)

## 1. Qué se construyó y por qué

El repositorio tenía dos figuras que se confundían: **R-01**, dueño de los datos de su PYME, y **R-05**, sin PYME y sin datos de negocio. El producto necesita una persona que cuide la plataforma: crear PYMES y usuarios, registrar máquinas y ver el estado de cada componente con su bitácora. La decisión quedó registrada en `docs/adr/0042-vigilante-de-la-aplicacion.md`: **R-05 pasa a llamarse Vigilante de la aplicación**, ve un panel operativo y puede usar una vista del técnico **solo para leer**, sin volverse técnico.

El lenguaje se fijó antes de tocar código (`grill-with-docs`): *Vigilante*, *Panel operativo*, *Interfaz técnico*. `CONTEXT.md` y la Matriz §6.1 usan esos mismos nombres.

## 2. Requisitos cubiertos (lenguaje universal)

| ID | Requisito | Cómo se comprobó |
|---|---|---|
| RF-30 | Ver el panel operativo, solo el Vigilante | R-05 obtiene 200; R-01 y R-04 obtienen 403 en el servidor |
| RF-31 | Crear una PYME desde el panel | Alta desde el teléfono; la PYME queda guardada y aparece en la bitácora |
| RF-32 | Crear un usuario desde el panel | Prueba automatizada: la contraseña se guarda cifrada y nunca se devuelve |
| RF-33 | Registrar una máquina de cualquier PYME desde el panel | Endpoint con validación de umbral y entrada en bitácora |
| RF-34 | Ver la interfaz del técnico solo para leer y volver al panel | Capturas 02 y 03; no hay controles de escritura ni token de técnico |

## 3. Evidencia de pruebas

| Tipo | Comando | Resultado |
|---|---|---|
| Interfaz | `flutter analyze` | Sin avisos |
| Interfaz | `flutter test` | **206 pruebas en verde**, incluidas 5 del panel |
| Backend | `pruebas/ejecutar_nucleo.sh -q` | **551 pruebas en verde** |
| Arquitectura, permisos, trazabilidad, acciones, paridad | `pruebas/ci-local.sh --solo ...` | Todas las etapas en verde; **34 requisitos** trazados |
| Secretos | gitleaks sobre 256 commits | 0 fugas |
| Despliegue | `git push origin main` | Commits `45b62c3`, `6a7a414` y `bc7e9de`; endpoints vivos en Render |

## 4. Verificación desde el teléfono

Dispositivo: Motorola moto g52 (`ZY22FWT7TP`), APK release con `API_URL=https://fabpilot-demo.onrender.com`, red USB con ADB.

1. Acceso con `vigilante@demo.fabpilot.mx`: correcto, pantalla inicial **Panel operativo** (`01_panel.png`).
2. Opción **Interfaz técnico**: muestra la pantalla del técnico con datos de ejemplo y aviso explícito; no aparece el botón de registrar paro (`02_interfaz_tecnico.png`).
3. **Volver al panel**: regresa sin cambiar de rol (`03_regreso.png`).
4. Alta de PYME desde la pestaña **Altas**: mensaje **"Guardado."**, campos limpios (`04_alta_guardada.png`) y entrada `crear pyme · pyme:4` en la bitácora consultada por API.

Las cuatro capturas están en `docs/evidencia/panel-vigilante-2026-11-30/`.

## 5. Seguridad

- **Control de acceso:** el panel y sus altas exigen token de R-05. R-01 y R-04 reciben **403** aunque conozcan las rutas. La app solo oculta; el servidor decide.
- **Sin datos de negocio ajenos:** el panel muestra salud, bitácoras y formularios de alta; no muestra paros, causas ni montos de otras PYMES.
- **Bitácora:** cada alta queda registrada con actor, acción, referencia y fecha; la bitácora no admite cambios ni borrados.
- **Sin secretos:** la contraseña de la demo viene del entorno del despliegue, nunca del código; el antiguo archivo versionado se retiró.

## 6. Usabilidad y límites honestos

- La etiqueta "Estado de los componentes" se acortó a **Componentes** para que no se parta en pantallas de 360 dp.
- El mensaje de una alta dice **Guardado.**, no "Nuevo componente".
- En Render, los componentes internos aparecen como **caídos** porque el núcleo no alcanza sus rutas de salud desde el contenedor; la base de datos aparece operativa. Es una señal real del entorno de despliegue, no un dato inventado.
- Sigue sin verificar el cifrado local en dispositivo (P-S14) y la evaluación de inyección con el modelo real; tampoco hay todavía una corrida completa del CI de GitHub en verde.

## 7. Cuentas y base local (actualización)

- `GET /api/observacion/v1/usuarios/` devuelve, solo a R-05, las tres cuentas reales: `admin@demo.fabpilot.mx` (R-01), `tecnico@demo.fabpilot.mx` (R-04) y `vigilante@demo.fabpilot.mx` (R-05). No devuelve contraseñas ni claves. R-01 y R-04 reciben 403.
- Al arrancar, `depurar_usuarios_demo` elimina cuentas demo sobrantes y falla cerrado si aparece una cuenta no demo; Render sigue arriba aunque falle la limpieza.
- RF-13 sigue fuera del MVP: `app.dart` ya no abre la base local al arrancar. El esquema cifrado y sus pruebas se conservan para cuando entre en alcance.

## 8. Skills de `skills-main/` usadas

`zoom-out` (mapa de módulos antes de tocar), `grill-with-docs` (roles y términos), `improve-codebase-architecture` (un módulo dueño de la observabilidad), `tdd` (una prueba por comportamiento), `diagnose` (lazo pantalla → bitácora → API) y `to-issues` (rebanadas, sin publicar issues).
