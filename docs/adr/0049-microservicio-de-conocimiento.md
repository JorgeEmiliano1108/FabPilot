# El conocimiento se extrae a `ms-conocimiento`, con SA-02 para lectura y escritura

Estado: aceptada (2026-12-02). Desarrolla el ADR 0044.

**Contexto.** ADR 0044 ubicó el módulo `conocimiento` dentro de C-03 para reducir operaciones durante el MVP. El puerto `BuscadorDeConocimiento` de C-04 ya separa el dominio del adaptador, así que extraer el módulo a un servicio propio no obliga a cambiar el grafo ni las herramientas. La aprobación de R-01 sigue ocurriendo en C-03 (Bitácora y rol humano); la tenencia de la base y el índice pasan a C-10.

**Decisión.**
1. `ms-conocimiento` (C-10) es un FastAPI hexagonal que posee en exclusiva la base `conocimiento`: búsqueda, creación/indexación, aprobación y rechazo. Expone `/v1/salud`, `/v1/buscar`, `/v1/manuales` y `/v1/manuales/{id}/aprobar|rechazar`.
2. Verifica SA-02 con su clave pública (ADR 0006 v2) y exige `conocimiento:leer` para búsqueda/listado y `conocimiento:editar` para escribir. La PYME siempre sale del token; el `pyme_id` del cuerpo solo se acepta si coincide.
3. C-04 sustituye el adaptador de C-03 por `ClienteConocimiento` apuntando a `URL_CONOCIMIENTO` y conservando el mismo puerto. C-03 mantiene su API de aprobación para R-01 y usa el mismo adaptador HTTP cuando `URL_CONOCIMIENTO` está definida; sin esa variable conserva la ruta SQL directa para desarrollo y pruebas.
4. Como C-03 necesita firmar SA-02 para escribir en C-10, el quadlet de Django monta `jwt_sa02_privada` solo para ese fin (alcance fijo en `conocimiento:editar`), con `uid=10001,mode=0400`. No puede usarla para iniciar diagnósticos: esa privada sigue en C-04 y el token lleva un alcance distinto.
5. La imagen se fija por digest en el quadlet; el servicio corre sin root, `ReadOnly=true`, capacidades eliminadas y sin red de salida.

**Riesgo aceptado.** Django pasa de verificar SA-02 a también emitirlo. Mitigación: la firma usa un alcance único y el token se construye en un solo módulo con `exp` corto; las pruebas verifican `sub`, `kid`, `alg`, `pyme` y `scope`.

**Consecuencias.** Nuevo paquete, Containerfile, quadlet, lockfile, pruebas de contrato y api, y actualización de Matriz §2.1/§6.2/§6.4. Los contratos OpenAPI de C-03/C-04 no cambian: el cambio queda detrás de sus puertos.

**Alternativas descartadas.** Mantener SQL en C-03 (acopla la BFF al índice vectorial); dar a C-03 la privada SA-01 (mayor poder que SA-02); exponer C-10 directamente a la app (saltar el BFF y su filtro por rol).
