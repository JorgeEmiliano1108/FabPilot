# Firma del release Android

Runbook de F-02 y ADR 0025. Cubre el almacén real, la custodia y la firma del APK por sideload. El fallo cerrado sin `key.properties` ya está implementado en `app/android/app/build.gradle.kts`.

## Estado

| Requisito | Estado |
|---|---|
| Decisión de custodia (ADR 0025) | Aceptada el 2026-11-19 |
| Custodio A (archivo cifrado) | **Pendiente de designar por escrito** |
| Custodio B (passphrase) | **Pendiente de designar por escrito** |
| Autorizador de firma | **Pendiente de designar por escrito** |
| Almacén generado | No |
| Ensayo de restauración | No |
| Teléfono Android para verificar | **No disponible** |
| JDK 17 con `javac` | **No disponible** (el equipo tiene JDK 25 sin `javac`) |

Sin los tres nombres, el almacén no se genera: una clave sin custodios es una clave perdida con pasos extra.

## 1. Custodia

| Elemento | Custodio | Ubicación | Uso |
|---|---|---|---|
| `fabpilot-release.jks.gpg` | A | Medio extraíble offline, cifrado | Firma |
| Passphrase del almacén | B | Gestor de contraseñas + sobre sellado | Descifrar y firmar |
| Sobre de recuperación (archivo + passphrase) | A y B | Segunda ubicación física, sellado | Solo catástrofe, con acta |
| Registro de firmas | Autorizador | Este documento o bitácora del proyecto | Auditoría |

Reglas:

- Nunca escribir la passphrase en un comando visible, en un archivo versionado ni en el historial del shell. Usar el gestor o `read -rs`.
- Nunca copiar el almacén al repositorio, a `~/.android`, a un contenedor, a Podman secrets ni a un artefacto de CI.
- El almacén descifrado vive en un directorio temporal `umask 077` y se borra al terminar, incluso si la firma falla.

Cifrado del almacén (una sola vez, con A y B presentes):

```bash
umask 077
gpg --symmetric --cipher-algo AES256 --output fabpilot-release.jks.gpg fabpilot-release.jks
shred -u fabpilot-release.jks
```

GPG pide la passphrase que custodiará B. El `.gpg` lo guarda A. El original se destruye. Se usa GPG y no otra herramienta porque `infra/scripts/respaldar.sh` ya la exige y el equipo operativo la conoce.

## 2. Generación (una sola vez, tras designar custodios)

Con A y B presentes, en un directorio temporal fuera del repositorio:

```bash
umask 077
keytool -genkeypair -keystore fabpilot-release.jks -alias fabpilot \
  -keyalg RSA -keysize 4096 -validity 10000 \
  -dname "CN=fabpilot, O=FabPilot" -storetype PKCS12
keytool -list -v -keystore fabpilot-release.jks -alias fabpilot
```

Anotar en el registro:

- fecha y participantes;
- huella SHA-256 del certificado;
- versión de `keytool` y de Java;
- ubicaciones de las dos copias.

Después, cifrar y destruir el original (§1). No generar otra clave «por si acaso»: dos claves vivas son dos formas de perder la buena.

## 3. Firma de un release

Precondiciones: `API_URL` HTTPS real, versión en `app/pubspec.yaml`, custodios y autorizador presentes, autorización escrita. Hace falta Flutter en el `PATH` (la estación lo tiene instalado pero no siempre enlazado: `export PATH=<ruta-de-flutter>/bin:$PATH`) y un JDK 17 con `javac`; el JDK 25 sin `javac` de esta estación no sirve para Gradle.

```bash
umask 077
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"; rm -f app/android/key.properties' EXIT

gpg --decrypt --output "$tmp/fabpilot-release.jks" /ruta/offline/fabpilot-release.jks.gpg

read -rsp 'storePassword: ' store_password; echo
read -rsp 'keyPassword: ' key_password; echo
{
  printf 'storeFile=%s\n' "$tmp/fabpilot-release.jks"
  printf 'storePassword=%s\n' "$store_password"
  printf 'keyAlias=fabpilot\n'
  printf 'keyPassword=%s\n' "$key_password"
} > app/android/key.properties
chmod 600 app/android/key.properties
unset store_password key_password

cd app
flutter build apk --release --dart-define=API_URL=https://<host>:8443
```

`app/android/key.properties` está en `.gitignore` y el `trap` lo borra junto con el almacén descifrado. Si el comando falla, el `trap` igual limpia.

## 4. Verificación

```bash
apksigner="$HOME/Android/Sdk/build-tools/36.0.0/apksigner"
"$apksigner" verify --print-certs build/app/outputs/flutter-apk/app-release.apk
adb install -r build/app/outputs/flutter-apk/app-release.apk
```

`apksigner` viene con las build-tools del SDK de Android, no con el JDK. Ajustar la versión de build-tools a la instalada.

Comprobar:

- la huella SHA-256 coincide con la del registro;
- el certificado no es `CN=Android Debug`;
- la app abre y apunta a la `API_URL` esperada;
- `flutter analyze` y `flutter test` siguen en verde.

Anotar en el registro: versión, fecha, huella, autorizador, resultado de la instalación.

## 5. Ensayo de restauración (obligatorio antes del primer release real)

1. Abrir el sobre de la segunda ubicación con A, B y autorizador; levantar acta.
2. Descifrar la copia en un directorio temporal y firmar un APK de prueba.
3. Comparar la huella con la del registro.
4. Repetir con la copia de A, de forma independiente.
5. Sellar de nuevo y registrar fecha y participantes.

Dos restauraciones independientes con la misma huella = custodia comprobada. Una sola = anécdota.

## 6. Compromiso o pérdida

- **Almacén comprometido:** tratarlo como incidente. Rotar la clave, publicar una versión nueva, avisar que hay que desinstalar y reinstalar (pérdida de datos locales por `allowBackup=false`).
- **Almacén perdido:** no hay actualización posible para las instalaciones existentes; misma salida que el compromiso.
- **Passphrase perdida:** abrir el sobre de recuperación con acta; si tampoco está, la clave está perdida.

## 7. Prohibiciones

- No usar la clave de depuración para un release.
- No versionar `key.properties`, `*.jks`, `*.keystore` ni el `.gpg`.
- No pasar contraseñas por argumentos de línea de comandos ni por variables de entorno exportadas.
- No firmar sin autorización escrita ni sin los dos custodios.
- No firmar con un JDK sin `javac`: el release debe construirse con JDK 17.
- No reutilizar esta clave como *upload key* si algún día se publica en Google Play.
