# Frontend: app Flutter

Decisiones: ADR 0002 (Riverpod), ADR 0003 (cifrado local). UI/UX en `DESIGN.md`. Código en `app/lib/`. Plataformas: Android (con base local) y web (sin persistencia, D-09, HU-15 opcional).

## 1. Capas

| Carpeta | Responsabilidad | Archivos clave |
|---|---|---|
| `nucleo/sesion` | Rol, sesión, almacén de tokens (`flutter_secure_storage`) | `sesion.dart`, `rol.dart`, `almacen_de_tokens.dart` |
| `nucleo/red` | Único cliente HTTP; base = proxy (RNF-01), estado de conexión, `SinConexion`, `SesionVencida`, `ErrorDelServidor` | `cliente_api.dart` |
| `nucleo/navegacion` | go_router con guarda por rol; cascarón con destinos | `enrutador.dart`, `cascaron.dart`, `destinos.dart` |
| `nucleo/tema`, `nucleo/estados` | Tokens visuales, estados de pantalla (carga, vacío, error) | `tokens.dart`, `estados.dart` |
| `datos/local` | Drift sobre SQLite3 Multiple Ciphers (solo nativo); clave en almacén seguro | `esquema_drift.dart`, `clave_de_cifrado.dart`, `base_local_{nativa,web}.dart` |
| `funciones/<tema>` | Una carpeta por función. Hoy solo `paros/` tiene lógica, con `dominio/`, `datos/`, `presentacion/` | `registrar_paro.dart`, `sincronizador.dart` |
| `l10n` | Textos en español | `textos_es.dart` |

Regla de dependencia: `presentacion` → `dominio` ← `datos`. El dominio de paros usa los puertos `RepositorioLocalDeParos` y `EnviadorDeParos` (`puertos.dart`); Drift y HTTP los implementan.

Regla de composición (regla 8 de `app/test/arquitectura/capas_test.dart`): `funciones/` no importa `package:flutter/material.dart`. Las páginas componen `ui/plantillas` y `ui/organismos`; Material, los colores y los tamaños de letra viven en `ui/` y `nucleo/tema/`. Una página que construye primitivas propias rompe el sistema atómico (ADR 0022).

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

Tablas Drift: `ParosPendientes` (uuid, maquina, tipo, causa, inicio, fin, `capturedAt`, estado, `ultimoError`) y `MaquinasCache` (solo lectura, para elegir máquina sin conexión). No se guardan alertas, borradores ni órdenes: aprobar exige usuario autenticado (Matriz §6.5).

## 3. Sincronización offline (RF-13)

1. El paro se guarda con UUID cliente y `capturedAt`; estado pendiente.
2. Al reconectar, `Sincronizador.sincronizar()` envía en lotes de 1 (supuesto) y reporta `Progreso`.
3. El servidor responde por UUID: `creado`, `duplicado` o `aRevision`; reenviar es idempotente (P-I05).
4. Fallos dejan el paro en `errorDeEnvio` con `ultimoError` y permiten «Reintentar». `SesionVencida` conserva la pantalla bajo el diálogo de reautenticación.

Estado: el cliente existe y está probado; **el endpoint del servidor responde 501** (HU-13), así que el flujo completo es **[objetivo]**.

## 4. Seguridad de la app (MASVS)

| Área | Control en el código | Estado |
|---|---|---|
| STORAGE | Tokens en almacén seguro; BD cifrada; clave generada y guardada aparte; copias de seguridad desactivadas (`allowBackup=false`) | P-S14 sin ejecutar en dispositivo |
| NETWORK | Solo HTTPS al proxy, con tráfico en claro desactivado en el manifiesto; ningún microservicio directo | Cert. de desarrollo autofirmado |
| AUTH | Guarda de rutas solo oculta; Django decide en cada petición | Implementado |
| PLATFORM/CODE | Sin lógica de negocio sensible en el cliente | Pantallas aún esqueleto |

## 5. Pruebas

`cd app && flutter test`: base cifrada y migraciones, sincronización, navegación por rol, red y estados. Las plantillas y los organismos tienen pruebas de widget propias; `PlantillaDeEsqueleto` pinta el título con encabezado semántico. Las siete pantallas siguen sin prueba de comportamiento hasta que dejen de ser esqueleto (P1–P7). `test/arquitectura/compilacion_android_test.dart` vigila el manifiesto y la firma de release.

## 6. Compilación

La base del proxy no tiene valor por defecto. Toda compilación que use la red debe pasar una URL HTTPS absoluta:

```bash
flutter build apk --release --dart-define=API_URL=https://10.0.2.2:8443
```

Sin `API_URL`, o con HTTP, esquema ausente, consulta o fragmento, `validarUrlDelProxy` lanza `StateError` al crear `clienteApiProvider` (fallo cerrado, RNF-01). Las barras finales se normalizan.

El APK release se firma solo con `app/android/key.properties`, que no se versiona (RNF-09). Copia `app/android/key.properties.example` y completa `storeFile`, `storePassword`, `keyAlias` y `keyPassword`. Si el archivo falta, está incompleto o el almacén no existe, cualquier tarea `*Release*` falla con un mensaje accionable; el release nunca hereda la clave de depuración. El almacén (`*.jks`, `*.keystore`) tampoco se versiona.

La distribución es por sideload, sin Google Play, y el almacén real se custodia fuera del repositorio con conocimiento partido entre dos personas (ADR 0025). Generación, cifrado, firma, verificación, ensayo de restauración y rotación están en `docs/operacion/firma-release.md`.

