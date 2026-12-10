# Evidencia de la app Flutter (C-01) — 25-nov-2026

## Toolchain

| Elemento | Versión / ruta |
|---|---|
| Flutter | 3.47.4 stable (`/home/paul/flutter`) |
| Dart | 3.13.3 |
| JDK (Gradle) | Temurin 21.0.13.1 local, `JAVA_HOME=/home/paul/.local/share/jdks/jdk-21.0.13.1+2` |
| Android SDK | 36.0.0, licencias aceptadas |

## Comandos reproducibles

```bash
export JAVA_HOME=/home/paul/.local/share/jdks/jdk-21.0.13.1+2
export PATH="$JAVA_HOME/bin:/home/paul/flutter/bin:$PATH"
cd app
flutter test                       # 168 pruebas en verde
flutter analyze                    # No issues found
export FABPILOT_KEY_PROPERTIES=/home/paul/.android/fabpilot-key.properties
flutter build apk --release        # build/app/outputs/flutter-apk/app-release.apk
```

## APK firmado (keystore de desarrollo)

- Archivo: `app/build/app/outputs/flutter-apk/app-release.apk`
- SHA-256: `a282622cd34e6575799e99f7cc9cd88146d5f3a1c38bb601c8004e9c6c862f93`
- Certificado: `CN=FabPilot Dev, OU=MVP, O=FabPilot, C=MX`
- Huella SHA-256 del certificado: `44315035fa76a26dce1eac9a8c4bc4486be87c87b25e0918101ab0101a365103`
- Keystore y propiedades: **fuera del repositorio**, en `/home/paul/.android/fabpilot-dev.jks` y `fabpilot-key.properties`. No hay secretos versionados.
- Verificación: `apksigner verify --print-certs` → firma válida.

## Pruebas de usabilidad básica (26-nov-2026)

Suite: `app/test/funciones/usabilidad_componentes_test.dart` (10 pruebas), ejecutada con `flutter test` → **168 pruebas en verde**, `flutter analyze` sin issues.

| Componente | Comprobación observable |
|---|---|
| C-01 · estados | lista vacía con mensaje y acción; error con texto humano y «Reintentar»; Alerta sin evidencia como resultado válido; ficha `C-7` citada como Evidencia (AG-05) |
| C-01 · Componentes | R-01 crea y desactiva desde el formulario; el repositorio recibe los datos |
| C-01 · Bitácora | R-04 elige Máquina, escribe la acción y el repositorio la registra |
| C-01 · Historial | filtra por Máquina y no muestra los Paros de la otra |
| C-01 · Informe | descarga el Markdown y lo muestra legible en pantalla |
| C-01 · Accesibilidad | pantalla de 360 × 640 dp con texto al 200 % conserva el botón de planta de ≥56 dp |

Dos ajustes salieron de esta ejecución (TDD rojo → verde):
1. `estadoDesdeAsync` ahora detecta `AsyncLoading` con error de Riverpod 3; antes un fallo de primera carga parecía una carga interminable.
2. P4 muestra el mensaje neutral «sin evidencia suficiente» aunque `causa_probable` llegue vacía, en lugar de dejar el cuerpo en blanco.

## Pantallas implementadas

P1 inicio de sesión, P2 máquinas (nivel de riesgo del panel), P3 paros (registro en línea + historial), P4 alerta/diagnóstico con Evidencia citada, P5 borradores con decisión de R-01, componentes (CRUD de R-01), bitácora técnica (R-04), historial por máquina e informe técnico Markdown descargable.

## Validación en dispositivo real (26-nov-2026)

| Dato | Valor |
|---|---|
| Dispositivo | Motorola moto g52 (`ZY22FWT7TP`), Android 13, 1080 × 2400 dp |
| Conexión | USB con autorización ADB; `adb reverse tcp:8080 tcp:8080` |
| Build validado | release firmado con keystore de desarrollo y `--dart-define=API_URL=http://127.0.0.1:8080` |
| Backend | pila Podman en marcha más un proxy HTTP temporal (`fabpilot-http-dev`) solo para evitar el certificado TLS autofirmado en el teléfono |

Flujos comprobados en pantalla (capturas `phone15`–`phone56` en `/tmp/opencode`):
login de R-01 y R-04; P2 Máquinas con chips de riesgo; P4 Alerta con diagnóstico y estado de evidencia; P3 registro de Paro (aparece como «Abierto»); P5 listado y aprobación de Borradores (cambia a «Aprobado»); Componentes crear/listar (nuevo «Husillo» visible); Bitácora técnica escribir como R-01 y R-04; Historial con filtro por máquina; Informe técnico Markdown descargable con datos reales. R-04 ve solo 4 destinos (Paros, Bitácora, Historial e Informe), sin Borradores/Componentes/Máquinas.

Hallazgos corregidos durante la validación (TDD rojo → verde + prueba en dispositivo):
1. `AndroidManifest.xml` no pedía `INTERNET` y Android bloqueaba HTTP: se añadió el permiso y una excepción `network_security_config` **solo para IPs de validación**. Retirar los dominios cleartext antes de una release de producción.
2. `MaquinaPanel/AlertaItem/BorradorItem` casteaban Decimal como `num`, pero DRF serializa Decimal como `String`: ahora se parsea con `double.parse(...)`.
3. Panel: `Decimal * double` daba `TypeError`; se cambió a `Decimal("0.75")`.
4. `GET /api/v1/borradores/` devolvía 404: `BorradorVista` no tenía `list/retrieve`. Añadidos y trazados en la matriz de denegación.
5. La base en vivo tenía historial de migraciones de otra versión: se reconciliaron los registros y columnas/tabulas (`numero_serie`, `traza_id`, `diagnostico_id`, `componentes_*`, `maquina_id`, `reloj_desfasado`) y se concedieron privilegios a `svc_django`.

## Auditoría posterior (02-dic-2026, F1)

`flutter test integration_test/app_auditoria_test.dart --device-id ZY22FWT7TP --no-uninstall` en el moto g52 conectado por USB: **4/4 en verde** (AUD-01 evidencia legible sin dato sensible, AUD-02 distribución de navegación de R-01, AUD-03 privilegio mínimo de R-04 y AUD-04 lenguaje/accesibilidad sin jerga de agente). La prueba de P-10 con etapa real del diagnóstico quedó cubierta además por widget test.

## Auditoría posterior (26-nov, segunda pasada)

Correcciones aplicadas y verificadas:
1. URL del proxy: se descartó la configuración editable en app (zero trust). Se volvió a `API_URL` de build, HTTPS obligatorio y sin cleartext.
2. `EnviadorApi` envía `uuid_cliente`; C-03 devuelve 200 + `duplicado:true` al reenviar. Probado en vivo (`id=10`, 201 → 200).
3. `PantallaAlerta`: ya no muestra alerta de otra máquina; «Sin evidencia citada» solo aparece cuando no hay citas.
4. T-04 busca por palabras (frases de causa probable), no por subcadena exacta.
5. Ventana de inferencia de C-05 = 6 h / 24 lecturas, igual al entrenamiento.
6. `get_object_or_404(Pyme, pk=...)` sin consulta redundante.
7. Padding/radio/espaciado de pantallas migrado a `Tokens` (Atomic Design).
8. BD en vivo: columnas legacy con NOT NULL sin default (`ip`, `reloj_desfasado`) recibieron default; historial de migraciones reconciliado. Sin cambios de esquema nuevos.

Estado final: `flutter analyze` limpio, **172 pruebas Flutter**, **414 núcleo**, 161 agentes, 86 predicción, 102 telemetría, 5 simulador. Contratos congelados sin deriva; matriz de roles coherente; secreto NIM confinado.

Pendiente de verificación en dispositivo: pantalla «Servidor»/URL runtime. Se instaló APK sin `--dart-define`, pero el teléfono quedó en pantalla de bloqueo durante la prueba; hace falta desbloquearlo para abrir cajón → Servidor → guardar `http://127.0.0.1:8080` (USB con `adb reverse`) o URL LAN válida. WiFi actual del teléfono (`19.73.10.x`) no alcanza la PC (`192.168.100.13`): sin cable, hay que conectarlo a la misma red o usar HTTPS con certificado confiable.

## Revisión final (zero trust)

- Sin pantalla «Servidor», sin `shared_preferences`, sin `/servidor`, sin botón en login.
- `urlDelProxy = String.fromEnvironment('API_URL', defaultValue: 'https://10.0.2.2:8443')`.
- `network_security_config.xml`: `cleartextTrafficPermitted=false`, sin dominios.
- Rebuild con `--dart-define=API_URL=https://<host-confiable>:8443`; certificado confiable por sistema.
- Verificado en dispositivo: APK release reinstalado; login sin botón «Configurar servidor» (captura `/tmp/opencode/zerotrust-login.png`). Sin ruta `/servidor`, sin `shared_preferences`.
- Suites finales: Flutter 170 green, núcleo 414, agentes 161, predicción 86, telemetría 102, simulador 5; contratos/matriz/secreto OK.

## Auditoría dentro de la app (05-dic-2026, S1–S11)

`flutter test integration_test/app_auditoria_test.dart --device-id ZY22FWT7TP --no-uninstall`: **AUD-01…04 y AUD-11…15, 9/9 en verde**, tanto con texto al 100 % como al 200 %. Se corrigieron desbordamientos en el diálogo de tareas, la confirmación de pago y `PantallaComponentes`, y se hicieron visibles antes de tocar la fila de evidencia y el botón «Sí». Sin `E/flutter`, tokens, correos ni serie en logcat. Detalle y captura en `docs/evidencia/auditoria-dispositivo-app.md`.

## Auditoría del acceso (09-dic-2026)

El enlace «¿Problemas para entrar?» abre una **ayuda** con tres pasos en lenguaje humano. La pantalla pública ya no muestra el servidor, la versión del build, el entorno del teléfono ni el detalle del último error (CWE-200: huella de infraestructura en el acceso). El **informe para soporte** (host, versión, entorno, último error y prueba de conexión) se arma y se copia solo al pulsar «Copiar informe para soporte»; nunca incluye correo ni contraseña, y en release redacta el cuerpo que devuelve el servidor y los nombres de tipos internos (en depuración conserva el detalle). `pruebas/seguridad/sin_infra_en_ui.sh` corre en el CI e impide que la capa de presentación vuelva a tocar `urlDelProxy` o `hostDelServidor`. El diálogo con esos datos se había añadido en `632198b` (07-dic-2026), después de la revisión zero trust que dejó el login sin configuración de servidor; esta es la corrección.

## Compatibilidad Android y confianza TLS (09-dic-2026)

- **SDK:** `minSdk 24` (Android 7.0) y `targetSdk 36`, fijados explícitamente en `android/app/build.gradle.kts` para que una actualización del SDK no cambie el mínimo sin decisión. Android 5/6 (API 21-23) **no se soportan**: Flutter 3.47 exige API 24 y bajarlo es un proyecto aparte. Evidencia real en dispositivo: moto g52 (Android 13, API 33). La matriz API 24/30/34/36 se ejecuta con `.github/workflows/app-emuladores.yml` (manual; `pruebas/seguridad/matriz_de_emuladores.sh` vigila que siga manual, cubra las cuatro APIs y no afloje la seguridad).
- **Corrida real en dispositivo (10-dic-2026):** `flutter test integration_test/app_auditoria_test.dart -d ZY22FWT7TP` en el moto g52 (Android 13, API 33): **9 de 9** auditorías de pantalla en verde (ficha de alerta, privilegio mínimo, lenguaje, tareas y consulta, plan, chat con cita, feedback y pago de prueba).
- **Matriz de Android real (10-dic-2026):** [corrida 48653068719](https://github.com/JorgeEmiliano1108/FabPilot/actions/runs/48653068719) de `.github/workflows/app-emuladores.yml` con las **cuatro APIs en verde** y 9/9 auditorías en cada una (DT-84 cerrada):

  | API | Android | Imagen | Duración | Resultado |
  |---|---|---|---|---|
  | 24 | 7.0 | `default` x86_64 | 5m13s | 9/9 |
  | 30 | 11 | `google_apis` x86_64 | 6m21s | 9/9 |
  | 34 | 14 | `google_apis` x86_64 | 8m07s | 9/9 |
  | 36 | 16 | `google_apis` x86_64 | 7m11s | 9/9 |

  La primera corrida ([48605765308](https://github.com/JorgeEmiliano1108/FabPilot/actions/runs/48605765308)) falló en las cuatro: en AVD de 480 dp, `PanelDeChat` desbordaba 84 px con el resumen del diagnóstico. Se arregló el panel (pie compacto bajo 300 dp) y la segunda quedó en verde.
- **ABIs:** arm64-v8a, armeabi-v7a y x86_64; no hay x86 de 32 bits (un emulador x86 antiguo no instalaría el APK).
- **Páginas de 16 KB** (requisito de Play para Android 15+): `zipalign -c -P 16` sobre el APK de release: **OK**. Librerías nativas alineadas a 0x4000 o 0x10000 en las tres ABIs (`readelf -lW`: `libsqlite3mc.so`, `libdartjni.so` 0x4000; `libapp.so`/`libflutter.so` 0x10000).
- **Rotación de CA:** la app solo confía en ISRG Root X1 (Let's Encrypt) y GTS Root R4 (Google Trust Services), por diseño (zero trust). Si el proveedor cambia de CA, todas las versiones fallan con «No pudimos verificar el servidor…» (`ErrorDeCertificado`). Procedimiento: añadir el ancla nueva en `android/app/src/main/res/raw/`, actualizarla en `network_security_config.xml`, publicar en Play **antes** de que caduque la actual y no desactivar el pinning como atajo. Un certificado caducado del servidor se ve con `openssl s_client -connect <host>:443`.
