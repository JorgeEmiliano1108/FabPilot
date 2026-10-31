# Autenticación entre servicios: token JWT firmado por cuenta (D-07)

Estado: propuesta

**Contexto.** D-07 pide un token de servicio firmado con alcances por cuenta (SA-01 a SA-04). Sin esto «red interna» equivale a confiar en todo.

**Decisión.** Cada llamada entre servicios lleva `Authorization: Bearer <JWT>` firmado (HS256, clave por cuenta como Podman secret), con claims `sub` (cuenta), `scope` y `pyme` (la PYME de la operación, fijada por el servidor, no por el LLM) y vida de 5 minutos [Supuesto]. Cada servicio valida firma, vigencia y alcance en una dependencia de entrada. Alcances: ver `docs/MATRIZ_TRAZABILIDAD.md` §6.2 y §6.3.

**Consecuencias.** mTLS puede sumarse sin cambiar el contrato. En el Sprint 0 la red `app` va en HTTP (D-06); TLS interno queda como deuda técnica.

**Alternativas descartadas.** mTLS desde el inicio: más trabajo operativo para el MVP. Llaves de API estáticas: no expiran ni llevan la PYME.
