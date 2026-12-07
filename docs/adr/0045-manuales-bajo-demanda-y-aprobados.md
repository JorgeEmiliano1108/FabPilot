# Los Manuales se obtienen bajo demanda y R-01 los aprueba antes de indexarlos

Estado: aceptada (2026-12-01). Post-MVP, desarrolla el plan explícito del ADR 0030.

**Contexto.** RF-16 quedó fuera del MVP por ToS, fragilidad del HTML y riesgo de inyección indirecta (LLM01:2025). Un cron de rastreo continuo aumenta la superficie de ataque y cambia el conocimiento sin que nadie lo haya revisado; dispararlo al registrar una Máquina bloquea el alta y enseña al usuario a esperar un proceso que no entiende.

**Decisión.**
1. El **Manual** es una cosa distinta de la **Ficha de modelo**: es un documento del fabricante, obtenido de una sola fuente permitida, que se cita por documento y página. La Ficha sigue siendo contenido curado y aprobado (ADR 0030).
2. No hay scraping en el MVP. En F3 se habilita una acción «Buscar manual» dentro del panel de la Ficha, pulsada por R-01. No existe cron ni alta automática.
3. El obtención usa allowlist de hosts, `robots.txt`, timeout, sin redirecciones, caché por URL+hash y sanitización HTML (se descartan `script`, `style` y atributos de evento). El resultado es Markdown con frontmatter YAML: `documento_id, marca, modelo, fuente, url, pagina, fecha_verificacion, hash_contenido, aprobado: false`.
4. R-01 ve el Markdown renderizado y aprueba o rechaza. `aprobado: false` nunca entra al índice ni al Asistente de IA. Un cambio de hash crea una versión nueva pendiente de aprobación; la anterior sigue vigente hasta que se apruebe la nueva.
5. Cada página indexada conserva `url`, `pagina` y `hash_contenido`; la cita `M-<id>#p<n>` debe estar en el conjunto recuperado o se dispara `CitaInventada`.

**Verificado el 2026-12-02 (F3).** El spike se hizo con `infra/manuales/ejemplo-haas-vf2.md`, un fixture local con frontmatter (`fuente`, `url`, `robots: permitido`) y host en allowlist; **no hubo tráfico a un fabricante real ni revisión legal cerrada**, así que no está listo para producción. `importar_manual` valida allowlist y robots, sanea HTML y lenguaje de instrucciones, crea el documento sin aprobar y lo fragmenta; C-10 vuelve a sanear antes de indexar (defensa en profundidad). R-01 previsualiza el Markdown y decide en P27. `pruebas/flujo_conocimiento.sh` levanta el pgvector y el microservicio reales, importa, aprueba y recupera el fragmento con página 14.

**Riesgo aceptado.** Una sola fuente puede estar incompleta o desactualizada. Mitigación: fecha de verificación, hash y aprobación visible; sin aprobación, no se cita. La validación legal del dominio es HITL y puede alargar F3.

**Consecuencias.** Comando de importación y bandeja «Manuales para revisar» en C-03, sin nuevo destino en la barra inferior (carga cognitiva), y pruebas de robots, allowlist, SSRF, HTML hostil, hash y aprobación.

**Alternativas descartadas.** Cron de rastreo (sin consentimiento y más inyección); disparo al registrar Máquina (bloquea el alta); búsqueda web abierta (SSRF y LLM01).
