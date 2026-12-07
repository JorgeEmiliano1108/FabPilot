# La ingesta web se aísla en `ms-ingesta` y nunca indexa por sí sola

Estado: aceptada (2026-12-04). Desarrolla los ADR 0045 y 0049.

**Contexto.** F3 dejó un comando local que importa Markdown ya saneado. El valor siguiente es traer conocimiento de la web bajo demanda, sin convertir a C-03 ni a C-10 en clientes de internet. C-10 posee el índice y no tiene salida (ADR 0049); C-03 es el BFF y no debe descargar páginas. Además, `robots.txt` no otorga licencia: hace falta un manifiesto legal por dominio.

**Decisión.**
1. El servicio nuevo **C-11 `ms-ingesta`** es el único con salida a internet. Es FastAPI hexagonal, sin base de datos y sin ruta a las redes internas; solo alcanza hosts de una allowlist comprobada por aplicación y por firewall.
2. C-03 encola la petición de R-01 en `IngestaDeManual`, valida el host y el esquema, y responde 202. Un comando temporizado (`procesar_ingestas`) llama a C-11, recibe Markdown con procedencia y lo guarda en C-10 como Manual **pendiente**.
3. C-11 usa SA-06 `svc-ingesta` con alcance `ingesta:extraer`; C-03 firma el token, C-11 verifica con la pública. SA-02 no se reutiliza para ampliar su poder.
4. La allowlist de producción nace vacía. Un dominio solo entra cuando existe un manifiesto con `estado: aprobado`, ToS revisada, licencia y `robots.txt` comprobado. Demo y CI usan fixtures sintéticos.
5. El resultado es Markdown con frontmatter (`fuente`, `url`, `marca`, `modelo`, `pagina`, `hash_contenido`, `fecha_verificacion`, `aprobado: false`) y marcadores `<!-- pagina: N -->`. Nada se indexa ni se cita sin aprobación de R-01.
6. Cambio de hash = versión nueva pendiente; la anterior sigue vigente. Existe revocación que desindexa y deja Bitácora.
7. S1 soporta HTML; el PDF con capa de texto y las citas por página llegan en S2. Los PDF escaneados devuelven `sin_texto`, sin OCR en esta entrega.

**Verificación inicial (2026-12-04).** `robots.txt` de `haascnc.com` permite `*`; el de `fanucamerica.com` bloquea `/cpresources/` y `/vendor/`; el de `siemens.com` bloquea query strings. Ninguno fue aprobado legalmente. Los tres quedan como candidatos, no como fuentes activas.

**Riesgo aceptado.** El contenido web sigue siendo dato no confiable: se sanea en C-11 y de nuevo en C-10 (defensa en profundidad). Una extracción imperfecta se corrige en la vista previa antes de aprobar.

**Consecuencias.** Nuevo pair de claves, secretos, quadlet, red de salida, migration en C-03, comando worker, bandeja de ingestas y pruebas de SSRF, robots, sanitización y aprobación.

**Alternativas descartadas.** Descargar desde C-03 (rompe su rol de BFF); dar salida a C-10 (rompe ADR 0049); allowlist en código sin revisión legal; scraping continuo; búsqueda abierta.
