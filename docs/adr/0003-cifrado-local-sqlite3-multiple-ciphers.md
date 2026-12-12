# Cifrado de la base local: SQLite3 Multiple Ciphers (provisional hasta el spike)

Estado: aceptada (2026-12-11). Se confirma con el spike de P-S14, ya ejecutado en el equipo (`app/test/datos/local/base_cifrada_test.dart`); queda pendiente la corrida en dispositivo físico, que es evidencia, no decisión.

**Contexto.** RF-13 exige guardar paros sin conexión cifrados en Android. La documentación de Drift recomienda SQLite3 Multiple Ciphers para apps nuevas y ofrece SQLCipher mediante `encrypted_drift` como alternativa. La web no guarda datos operativos.

**Decisión.** Drift sobre `NativeDatabase` con SQLite3 Multiple Ciphers. La clave se genera en el dispositivo y vive en el almacén seguro del sistema (`flutter_secure_storage`), nunca en el código ni en la base. El acceso a Drift se aísla con importación condicional por plataforma para que la compilación web no lo incluya. El spike (`app/spike_cifrado/`) debe demostrar: no abre sin la clave, y migra de n a n+1.

**Consecuencias.** Si el spike falla en dispositivo, se sustituye solo el adaptador de apertura de base (una función). Las pruebas con la base cifrada exigen emulador o dispositivo; sin uno, el spike solo valida el cifrado en el equipo (limitación declarada).

**Alternativas descartadas.** SQLCipher: válida y madura, pero con una dependencia adicional; queda como plan B. Base sin cifrar: viola A04:2025 y D-09.
