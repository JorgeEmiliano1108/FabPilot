# Autenticación de usuarios: simplejwt con tiempos configurables

Estado: aceptada (v1, 2026-11-08: bloqueo por intentos y límite de ritmo en PL-08; la rotación de refresh va en PL-09)

**Contexto.** RF-01: token de acceso de 15 min y de refresco de 8 h, bloqueo de 15 min tras 5 intentos [meta propuesta].

**Decisión.** `djangorestframework-simplejwt` con `ACCESS_TOKEN_LIFETIME` y `REFRESH_TOKEN_LIFETIME` leídos de variables de entorno (15 y 480 min por defecto). El rol viaja en el token solo para que la app muestre u oculte; Django decide en cada petición con la base de datos (MASVS-AUTH).

**Consecuencias.** Un rol cambiado se refleja cuando vence el acceso. La lista de revocación no se implementa en el MVP.

**Alternativas descartadas.** Sesiones de Django con cookies: mal ajuste para una app móvil y para CSRF.

**Bloqueo por intentos y límite de ritmo (PL-08, DT-04, P-U01; 2026-11-08).**
- **Regla:** tras 5 intentos fallidos seguidos de un correo, ese correo queda bloqueado 15 minutos [meta propuesta de RF-01]. Mientras dura, el acceso responde **429 con `Retry-After`** y **no se evalúa la contraseña, ni siquiera la correcta**, para que el bloqueo no sirva de oráculo. Un acceso correcto reinicia el contador, y los fallos más viejos que la ventana de 15 minutos no se acumulan. Configurable con `LOGIN_MAX_FALLIDOS` y `LOGIN_BLOQUEO_MINUTOS`.
- **Dónde vive:** en PostgreSQL (`cuentas_intento_acceso`, migración 0002), no en memoria, porque gunicorn corre con 2 procesos y un contador por proceso permitiría el doble de intentos. La fila se bloquea con `select_for_update` al contar. Según `infra/postgres/init-servicio.sh`, `svc_django` recibe SELECT, INSERT y UPDATE por defecto en las tablas que crea el rol de migraciones, así que no se necesita ningún permiso extra ni DELETE (el reinicio es un UPDATE). **Esto se leyó en el script; no se probó contra la base real con sus roles**: las pruebas corren como superusuario de un PostgreSQL desechable.
- **Sin enumeración de cuentas:** la clave es el SHA-256 del correo normalizado (minúsculas, sin espacios), y se cuenta también para correos que no existen. Un correo inexistente y uno real se comportan igual (401 y, al sexto, 429), y la tabla no guarda correos en claro.
- **Límite de ritmo:** DRF `ScopedRateThrottle` por IP, solo en acceso (20/min) y refresco (30/min) [Supuesto: los valores]. `NUM_PROXIES=1` porque C-02 sobrescribe `X-Forwarded-For` con la IP real del cliente. La caché es la del proceso, así que con 2 procesos el límite efectivo puede llegar al doble; la garantía fuerte es el bloqueo por cuenta. Nginx ya limita el ritmo general de la API.
- **Registro:** al bloquear una cuenta se escribe un aviso con los 12 primeros caracteres de la huella, nunca el correo. No pasa por la bitácora porque ningún código la escribe todavía.
- **Verificado:** 14 pruebas nuevas (`nucleo/tests/test_bloqueo_de_acceso.py`; núcleo 62 passed y 9 xfailed). Nueve mutaciones del código (umbral, ventana, normalización, duración, reinicio, consulta del bloqueo, ambos límites de ritmo y `NUM_PROXIES`) hacen fallar al menos una prueba. `makemigrations --check` no detecta cambios; el contrato OpenAPI no cambia; Semgrep da 0 hallazgos ERROR y gitleaks no encuentra fugas.
- **Riesgos que quedan:** (1) **bloqueo como arma:** quien conozca un correo puede bloquearlo 15 minutos una y otra vez; es el costo de la regla de RF-01 y se acota con el límite de ritmo por IP y el de Nginx, sin eliminarse. (2) Un atacante con muchas IPs puede probar contraseñas, 5 por correo y ventana, sin pasar el límite por IP. (3) `Retry-After` revela que la cuenta está bloqueada, a quien ya agotó los 5 intentos. (4) El contrato OpenAPI no documenta el 429. (5) Se confía en `X-Forwarded-For` solo si el tráfico entra por C-02; el puerto del núcleo no está publicado (P-S09).
- **Aplicarlo en una pila en marcha:** hay que ejecutar `infra/scripts/migrar-nucleo.sh` (migración 0002) antes de reiniciar `django`; sin la tabla, el acceso responde 500.
