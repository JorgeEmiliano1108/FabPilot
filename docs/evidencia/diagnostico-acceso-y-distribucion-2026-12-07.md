# Diagnóstico de acceso y distribución del APK — 07-dic-2026

**Alcance:** el inicio de sesión falla en los teléfonos de los testers con «No pudimos iniciar sesión.
Inténtalo de nuevo.», mientras que en el teléfono del desarrollador funciona. Los teléfonos remotos no se
pueden conectar por ADB, así que el diagnóstico tiene que viajar dentro de la app. Además se necesitaba una
forma de compartir el APK por un enlace en una página web.

## Lo que se estableció

| Comprobación | Resultado |
|---|---|
| `GET /api/v1/salud` del despliegue | 200 |
| `POST /api/v1/auth/token/` con las cuentas demo | 200 con JWT (R-01 y R-04) |
| APK en el teléfono del desarrollador | Funciona con la release que lleva `API_URL` |
| Teléfonos de los testers | Fallan con el mensaje genérico |

El mensaje que ven los testers es el *fallback* de `mensajes_de_acceso.dart`: se muestra para cualquier error
que la app no clasifica. El código tenía dos huecos que lo alimentaban:

1. **`ProviderException` de Riverpod.** Si `API_URL` está vacía, `clienteApiProvider` lanza `StateError`,
   pero Riverpod lo envuelve en `ProviderException`. El mapeo solo conocía `StateError`, así que una build
   sin URL se veía como el genérico «No pudimos iniciar sesión» y no como «La app no está configurada».
2. **Errores sin traducir:** 5xx del proxy, cuerpos que no son JSON (`FormatException`),
   `RespuestaInesperada` y fallos del almacén seguro del teléfono.

La hipótesis principal del fallo remoto sigue siendo que cada teléfono tiene una APK distinta (de sesiones
anteriores), pero el mensaje genérico impedía confirmarlo.

## Cambios

| Cambio | Dónde |
|---|---|
| Mensaje propio para 5xx, respuesta inesperada o no-JSON y almacén seguro | `app/lib/funciones/inicio_sesion/presentacion/mensajes_de_acceso.dart` |
| Se desenvuelve `ProviderException` conservando la causa real | ídem |
| Diagnóstico desde P1: versión instalada, servidor, entorno, último error, prueba real de `/api/v1/salud` y «Copiar detalles» | `app/lib/funciones/inicio_sesion/datos/diagnostico.dart`, `presentacion/dialogo_diagnostico.dart` |
| Versión leída del APK instalado (`package_info_plus`) | `app/pubspec.yaml` |
| Página de instalación con QR e instrucciones | `sitio-pruebas/index.html`, `.github/workflows/pagina.yml` |

El informe **no incluye** correo, contraseña ni tokens (una prueba lo comprueba).

## Verificación

- `flutter analyze`: sin hallazgos.
- `flutter test`: **256** pruebas en verde (incluye 4 del diagnóstico y el mapeo de cada error nuevo).
- APK release 0.1.1 (2) compilada con `pruebas/render/construir_apk.sh`; el guard confirma
  `API_URL=https://fabpilot-demo.onrender.com` embebida.
- SHA-256 del APK publicado:
  `756862efa2f64e9495cf1b740807e1f9b0fdcc8d055baeafbf050ed494c888af`.

## Distribución

| Pieza | Enlace |
|---|---|
| Release con el APK | https://github.com/JorgeEmiliano1108/FabPilot/releases/tag/v0.1.1 |
| Descarga estable (última versión) | https://github.com/JorgeEmiliano1108/FabPilot/releases/latest/download/fabpilot.apk |
| Página de instalación | https://jorgeemiliano1108.github.io/FabPilot/ |

Instrucciones para el tester: abrir el enlace en el teléfono, descargar, permitir instalar apps desconocidas
para el navegador, «Instalar de todos modos» si Play Protect avisa y, si había otra firma, desinstalar antes.

## Cierre de la publicación (08-dic-2026)

El push inicial falló por un corte de red hacia GitHub (ni HTTPS ni SSH: `no route to host`), por eso la
página respondía **404**: Pages estaba habilitado pero sin artefacto. Al volver la red se publicó y se
verificó el circuito completo:

| Comprobación | Resultado |
|---|---|
| `git push origin HEAD:main` | `7a66058..21b87c3` |
| Workflow `pagina` | `completed success` (run 47964789631) |
| `GET https://jorgeemiliano1108.github.io/FabPilot/` | **200**, con el título, el botón «Descargar FabPilot (APK)» y el enlace al release |
| `GET …/releases/latest/download/fabpilot.apk` | **200**, `application/vnd.android.package-archive`, 62 545 459 bytes |
| SHA-256 del APK descargado del enlace | `756862efa2f64e9495cf1b740807e1f9b0fdcc8d055baeafbf050ed494c888af` (idéntico al probado) |
| Tag `v0.1.1` | re-apuntado a `21b87c3` (`target=main`), para que el release apunte al código publicado |

El 404 que vio el usuario era, por tanto, consecuencia del corte de red y no de la página ni del enlace.

## Cómo se confirma el fallo remoto la próxima vez

1. Pedir al tester que intente entrar y, si falla, pulse **¿Problemas para entrar? Ver diagnóstico**,
   **Probar conexión** y **Copiar detalles**.
2. El informe dice versión instalada, host del servidor, si hay red/TLS y el error exacto.
3. Si la versión no es la última o el servidor no está configurado, reinstalar la APK del enlace.
4. Si el servidor responde en la prueba pero el acceso falla, el error exacto del informe decide entre
   credenciales, bloqueo o respuesta inesperada.
