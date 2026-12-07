# Custodia de la firma Android

Estado: aceptada (F-02, 2026-11-19). Cierra la parte de custodia que F-02 dejó abierta; el runbook operativo vive en `docs/operacion/firma-release.md`.

**Contexto.** F-02 hizo que el release falle de forma cerrada sin `key.properties`, pero no existía un almacén real ni una forma de custodiarlo. El APK se distribuye por sideload, sin Google Play. Perder el almacén impide actualizar una app ya instalada, y como `allowBackup=false`, reinstalar borra los datos locales del teléfono.

**Decisión.**
1. **Sideload, sin Play App Signing.** La clave local es la única cadena de actualización. Migrar a Play más adelante exige una *upload key* distinta; no se reutiliza esta.
2. **Fuera del repositorio y de la estación de trabajo.** El almacén se guarda cifrado en un medio extraíble offline; hay una copia sellada en una segunda ubicación física. Nunca entra a git, a la nube, a un artefacto de CI ni al historial de shell.
3. **Conocimiento partido y dos personas.** El custodio A guarda el archivo cifrado; el custodio B guarda la passphrase. Ninguno puede firmar solo. Cada firma se autoriza por escrito y se anota con versión, fecha y huella SHA-256.
4. **No es un secreto de ejecución.** No va a Podman secrets: esos secretos son del runtime del servidor, y el almacén solo existe en la estación de firma y en sus copias. Meterlo en el servidor ampliaría la superficie sin necesidad.
5. **Copia de recuperación con regla de dos personas.** El sobre de la segunda ubicación contiene archivo y passphrase, y solo se abre con ambos custodios y el autorizador presentes, dejando registro. Sin ese sobre, la pérdida de cualquiera de los dos custodios pierde la clave.
6. **Rotación equivale a reinstalar.** Android no acepta una actualización firmada con otra clave sobre la misma aplicación: rotar obliga a desinstalar, con pérdida de datos locales. Se trata como incidente, no como operación rutinaria.

**Consecuencias.** La custodia no depende de infraestructura nueva. El coste es operativo: dos personas, dos ubicaciones, un ensayo de restauración antes del primer release real y un registro de firmas. Si hoy no hay dos personas designadas, la custodia no existe todavía y el release real queda bloqueado; se registra como riesgo aceptado con fecha de revisión, no como control cumplido.
