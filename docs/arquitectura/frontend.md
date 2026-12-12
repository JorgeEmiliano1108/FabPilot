# Frontend: app Flutter

Decisiones: ADR 0002 (Riverpod), ADR 0003 (cifrado local). UI/UX en `DESIGN.md`. Código en `app/lib/`. Plataformas: Android (con base local) y web (sin persistencia, D-09, HU-15 opcional). La app habla solo con el proxy en 8443 (documentado; objetivo 443 fuera de alcance, Matriz §9.2) y consume los contratos congelados en T0 (`contratos/CONGELADOS.md`).

Entorno verificado: Flutter 3.47.4 / Dart 3.13.3, 196 pruebas en verde el 28-nov y APK release firmado. Las pantallas de negocio del MVP están implementadas (Matriz §9.5); RF-13 y RF-25 siguen fuera.

## 1. Capas

| Carpeta | Responsabilidad | Archivos clave |
|---|---|---|
| `nucleo/sesion` | Rol, sesión, almacén de tokens (`flutter_secure_storage`) | `sesion.dart`, `rol.dart`, `almacen_de_tokens.dart` |
| `nucleo/red` | Único cliente HTTP; base = proxy (RNF-01), estado de conexión, `SinConexion`, `SesionVencida`, `ErrorDelServidor` | `cliente_api.dart` |
| `nucleo/navegacion` | go_router con guarda por rol; cascarón con destinos. Roles: R-01 Administrador y R-04 Técnico; R-02/R-03 retirados (D-33, ADR 0021) | `enrutador.dart`, `cascaron.dart`, `destinos.dart` |
| `nucleo/tema`, `nucleo/estados` | Tokens visuales, estados de pantalla (carga, vacío, error) | `tokens.dart`, `estados.dart` |
| `datos/local` | Drift sobre SQLite3 Multiple Ciphers (solo nativo); clave en almacén seguro | `esquema_drift.dart`, `clave_de_cifrado.dart`, `base_local_{nativa,web}.dart` |
| `funciones/<tema>` | Una carpeta por función, con `presentacion/` y, cuando aplica, `datos/` y `dominio/` (paros, alertas, borradores, hoy, maquinas, catálogo, mantenimiento, informe, bitácora). Los providers de datos viven en `datos/`, no en las pantallas | `paros/datos/paros_notifier.dart`, `hoy/datos/hoy_providers.dart` |
| `l10n` | Textos en español | `textos_es.dart` |

Regla de dependencia: `presentacion` → `dominio` ← `datos`. El dominio de paros usa los puertos `RepositorioLocalDeParos` y `EnviadorDeParos` (`puertos.dart`); Drift y HTTP los implementan.

```mermaid
flowchart LR
  UI[presentacion] --> DOM[dominio: registrar_paro, sincronizador]
  DOM --> P[puertos]
  P --> LOC[datos/local: Drift cifrado]
  P --> API[nucleo/red: cliente_api]
  API -->|HTTPS| PX[Proxy C-02]
  SES[nucleo/sesion] --> API
  RUT[nucleo/navegacion] --> SES
```

## 2. Datos locales (Android)

Tablas Drift (esquema v3): `ParosPendientes` (uuid, maquina, tipo, causa, inicio, fin, `capturedAt`, estado, `ultimoError`, `propietario`) y `MaquinasCache` (solo lectura, para elegir máquina sin conexión). No se guardan alertas, borradores ni órdenes: aprobar exige usuario autenticado (Matriz §6.5). `propietario` es el correo de la sesión que creó el paro: `RepositorioPorPropietario` solo muestra y actualiza los de la cuenta actual, y las filas antiguas sin dueño se adoptan una vez. Al cerrar sesión se purga la caché de máquinas y catálogo y se avisa de los paros sin enviar; los paros no se borran.

## 3. Sincronización offline (RF-13)

1. El paro se guarda con UUID cliente y `capturedAt`; estado pendiente. La causa se limita a 200 caracteres (contrato) en el formulario y en el dominio, y todas las fechas viajan en UTC.
2. Al reconectar, `Sincronizador.sincronizar()` envía en lotes de 1 (supuesto) y reporta `Progreso`.
3. El servidor responde por UUID: `creado`, `duplicado` o `aRevision`; reenviar es idempotente (P-I05).
4. Fallos dejan el paro en `errorDeEnvio` con `ultimoError` y permiten «Reintentar». `SesionVencida` conserva la pantalla bajo el diálogo de reautenticación.

Estado: **implementada en la app** (`funciones/paros`). Al fallar la red, el paro se guarda en la base local cifrada con su UUID; la pantalla de Paros muestra los pendientes con su estado, envía al reconectar o a demanda, permite cerrar en el teléfono y conserva el error con su motivo. En web no hay base local (D-09) y la app lo explica al intentar guardar sin conexión. La base se abre de forma perezosa al entrar a Paros, no al arrancar.

## 4. Seguridad de la app (MASVS)

| Área | Control en el código | Estado |
|---|---|---|
| STORAGE | Tokens en almacén seguro; BD cifrada; clave generada y guardada aparte | P-S14 sin ejecutar en dispositivo |
| NETWORK | Solo HTTPS al proxy en 8443; ningún microservicio directo | Cert. de desarrollo autofirmado |
| AUTH | Guarda de rutas solo oculta; Django decide en cada petición (R-01, R-04; R-05 fuera de la PYME) | Implementado |
| PLATFORM/CODE | Sin lógica de negocio sensible en el cliente | P2–P5 aún esqueleto; sin APK release firmado |

## 5. Pruebas

`cd app && flutter test`: base cifrada y migraciones, aislamiento por propietario, sincronización, navegación por rol, red y estados. 576 pruebas en verde el 11-dic; hay pruebas de widget y recorrido en dispositivo (Matriz §9.5); RF-13 y RF-25 siguen fuera.
 (test(bitacora): probar lectura y escritura por rol desde la pantalla)
