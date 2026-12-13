# TLS servidor con CA local en la red interna (DT-08)

Estado: aceptada (2026-12-06). Resuelve R-1 sin exigir mTLS en esta ola.

**Contexto.** La red `app` llevaba HTTP en claro entre el proxy, Django y los cinco microservicios. La identidad entre servicios ya se resuelve con JWT Ed25519 por cuenta (ADR 0006 v2); lo que faltaba era confidencialidad en el transporte. La CA local ya existía para el móvil, pero solo emitía una hoja para el proxy.

**Decisión.**
1. `certificados.sh` emite una hoja por proceso (`django`, `ms-agentes`, `ms-conocimiento`, `ms-ingesta`, `ms-prediccion`, `ms-telemetria`), cada una con su clave y SAN con su nombre DNS y `127.0.0.1`. No se comparte una clave entre servicios.
2. Gunicorn y los cinco uvicorn escuchan TLS en `0.0.0.0:8000` con esas hojas. Los clientes verifican el certificado del servidor con la CA local montada como secreto (`CA_CERT_FILE`).
3. El proxy usa `https://` aguas abajo con `proxy_ssl_verify on`, `proxy_ssl_trusted_certificate` y `proxy_ssl_name` fijado por servicio.
4. Las URLs internas de los Quadlet pasan a `https://`; los healthchecks verifican con la CA.
5. **No se exige mTLS en esta ola**: el cliente no presenta certificado. La autenticación sigue siendo el JWT de servicio; TLS aporta cifrado y evita que un destino inyectado hable con HTTP en claro.

**Riesgo aceptado.** En Render los servicios corren en loopback dentro de un mismo contenedor y siguen en HTTP; no hay red `app` que cifrar. La pila viva necesita rotar certificados y reiniciar para que el SAN nuevo esté activo: es una tarea operativa, no un cambio de código.

**Riesgo conocido (2026-12-12, DT-09/DT-45).** Las unidades Quadlet fijan las imágenes por digest (`Image=sha256:…`) y esos digests son anteriores a este ADR. Por eso la pila viva sirve HTTP en `:8000` mientras el healthcheck configurado espera HTTPS: el contenedor queda `unhealthy` aunque el servicio responda, y el proxy lo alcanza porque habla HTTP aguas abajo. `pruebas/smoke_test.sh` lo distingue («responde por HTTP pero no por HTTPS»). Corregirlo exige reconstruir las imágenes, repinarlas y actualizar `infra/imagenes.sha256`: es una tarea de infraestructura separada, no se hace a ciegas en esta iteración.

**Consecuencias.** 13 unidades montan hoja y CA; `pruebas/seguridad/tls_interno.sh` falla si aparece una URL interna `http://`, si un servidor no declara su certificado o si el proxy deja de verificar. Las suites de servicios y el núcleo siguen en verde porque en pruebas no existe el archivo de CA y los clientes usan la verificación estándar.

**Alternativas descartadas.** mTLS completo (más superficie operativa sin ganar autorización sobre lo que ya da el JWT); confiar en la red Podman como control único (R-1); certificado único compartido (una filtración comprometería todos los servicios).
