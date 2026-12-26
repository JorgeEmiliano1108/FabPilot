# Propuesta: conocimiento verídico y útil para el multiagente

Estado: **propuesta** (2026-12-25), sin aprobar ni implementar. Desarrolla los ADR 0045, 0050, 0051 y 0054. Método: `skills-main/` (`grill-with-docs`, `improve-codebase-architecture`, `to-issues`).

## 1. Decisión recomendada
**No hacer minería web de máquinas en general, ni contratar un servicio de scraping para ello.** En su lugar, tres fuentes, en este orden:

1. **El Manual que la PYME ya tiene**, subido en PDF por el Técnico. Es el de su máquina exacta.
2. **La experiencia de su propia planta**: paros cerrados con causa confirmada.
3. **Descarga puntual desde fabricantes autorizados**, con el servicio de ingesta que ya existe (`ms-ingesta`, C-11).

Por qué no la minería abierta:
- **Veracidad:** foros, distribuidores y copias mezclan variantes y años. Un intervalo o un límite del modelo equivocado puede dañar la máquina o a una persona.
- **Derechos:** `robots.txt` no concede licencia (ADR 0050). Los tres fabricantes candidatos (Haas, Fanuc, Siemens) siguen sin aprobación legal. No encontré confirmación de una excepción mexicana para minería de textos; debe revisarlo un abogado.
- **Seguridad:** cada página ajena puede traer instrucciones ocultas para el modelo (LLM01) y contenido manipulado (LLM04).
- **Costo:** mantener extractores por sitio compite con lo que hoy limita al asistente, que no es la falta de páginas (sección 2).

Un servicio externo de scraping resuelve la descarga, no la veracidad ni los derechos, y añade un tercero. Solo tendría sentido para un dominio ya autorizado que C-11 no pueda leer.

## 2. Qué limita hoy al asistente
Comprobado el 2026-12-25 ejecutando el código, salvo donde se indica lectura.

| # | Hallazgo | Efecto para el Técnico |
|---|---|---|
| H1 | **Corregido (DT-142).** La versión anterior decía que un diagnóstico sin citas quedaba `completo`: era falso, el dominio exige una cita; la comprobación usó un modelo falso que la saltaba. El defecto real era que «sin evidencia suficiente» no quedaba con ese estado | Resuelto |
| H2 | La búsqueda exige que el fragmento contenga **todas** las palabras. El diagnóstico solo busca «marca modelo»: «Haas VF-2» no encuentra «Cambiar el aceite del husillo cada 500 horas» | Un Manual aprobado casi nunca llega al diagnóstico |
| H3 | En el chat, «¿cada cuánto cambio el aceite del husillo?» tampoco encuentra ese párrafo | «Sin evidencia» aunque el dato exista |
| H4 | El filtro de acciones rechaza «¿En qué orden aprieto los tornillos?» y «¿Cuál es la fecha de compra?» | Preguntas legítimas rechazadas |
| H5 | Se valida que la cita **exista**, no que **respalde** lo dicho (lectura) | Cita real, afirmación falsa |
| H6 | Existe búsqueda por vectores, pero nada genera los vectores (lectura) | Sin sinónimos ni manuales en inglés |
| H7 | Solo cabe **un** Manual aprobado por marca y modelo; aprobar otro retira el anterior (lectura) | No conviven operación, mantenimiento y alarmas |
| H8 | Las tareas se extraen solo con patrones en español; sin OCR ni carga de PDF desde la app (lectura) | Los manuales en inglés no producen tareas |
| H9 | La evaluación tiene 6 casos y no ejecuta el modelo; el ADR 0054 pide 30 preguntas | No se puede afirmar que mejora |
| H10 | La demo de Render no levanta conocimiento ni ingesta | Allí el asistente no puede citar manuales |

Lo que ya está bien y se conserva: citas inventadas rechazadas, aprobación humana, aislamiento por PYME, saneado doble, presupuesto por ejecución y chat de solo lectura.

## 3. Cómo se consigue cada cualidad

### Verídico: de dónde sale y para qué máquina vale
Cada afirmación muestra su nivel:

| Nivel | Origen | Uso |
|---|---|---|
| **Fabricante** | Manual aprobado, con página | Intervalos, límites, alarmas y seguridad |
| **Tu planta** | Paro cerrado con causa confirmada | Causas probables y qué funcionó |
| **Medido** | Lecturas y puntaje de riesgo | Qué está pasando, no por qué |
| **Sin verificar** | Todo lo demás | No se muestra como respuesta |

Regla dura: un valor numérico o un aviso de seguridad solo sale del nivel Fabricante. Si dos fuentes se contradicen, se muestran ambas y decide el Técnico.

### Estructurado: datos, no solo párrafos
Nuevo término, **Dato técnico**: la unidad mínima que se revisa y se cita.

```
tipo:       intervalo | límite | alarma | procedimiento | repuesto | seguridad
componente: husillo          valor: 500       unidad: horas
condición:  uso normal       aplica a: Haas VF-2 (variante o serie, si el Manual la distingue)
cita:       «Cambiar el aceite del husillo cada 500 horas»   M-11#p14
versión del Manual, hash, quién lo aprobó y cuándo
```

El modelo de lenguaje puede **proponer** datos desde el PDF; el código comprueba que la cita textual exista en esa página y el Técnico aprueba viendo dato y página juntos. Alimenta el Plan de mantenimiento, el diagnóstico y el chat desde un solo lugar.

### Confiable: comprobar antes de mostrar
1. Sin al menos una cita válida no hay diagnóstico `completo`, ni borrador de repuesto.
2. Todo número con unidad de la respuesta debe aparecer en el fragmento citado. Lo comprueba código, no otro modelo.
3. La respuesta se entrega por afirmaciones, cada una con su cita; la que no la tenga se elimina.
4. Si no alcanza, el asistente dice **qué falta**: «No hay Manual aprobado de esta máquina. Súbelo aquí».

### Útil: lo que el Técnico necesita junto a la máquina
- **Qué pasa**, **qué revisar primero** (máximo tres pasos) y **qué necesitas**, en ese orden.
- La cita abre la página exacta del Manual.
- Avisos de seguridad del Manual antes de los pasos, nunca redactados por el modelo.
- Al cerrar el paro: «¿Era esta la causa?». Un toque crea un **Caso resuelto** de la planta.
- Ficha y datos aprobados disponibles sin conexión.

## 4. Qué hace cada agente
No hacen falta más agentes: hace falta mejor evidencia.

| Agente | Hoy | Propuesto |
|---|---|---|
| AG-01 Supervisor | Decide el siguiente paso | Detiene el flujo si falta evidencia y dice cuál |
| AG-02 Monitor | Lee lecturas | Resume qué señal cambió; ese resumen guía la búsqueda |
| AG-05 Conocimiento | Busca «marca modelo» | Busca por señal, componente y causas de paros; combina palabras y significado |
| AG-03 Diagnóstico | Causa e identificadores | Afirmaciones con cita, pasos y verificación numérica |
| AG-04 Abastecimiento | Busca por el texto del modelo | Busca por componente del catálogo (cierra el resto de DT-61) |

## 5. La web, con límites
- **Descubrir no es ingerir.** Una búsqueda puede devolver enlaces de dominios autorizados; el Técnico elige uno y C-11 lo trae.
- **Alta de un dominio:** términos revisados, permiso o licencia registrada, `robots.txt` y responsable. La lista sigue naciendo vacía.
- **Vigilancia:** solo de documentos ya aprobados; si cambia el hash, llega una versión pendiente. Sin rastreo de sitios.
- **Compartir entre empresas:** un Manual subido por una PYME queda en esa PYME. Un catálogo común exige licencia.
- **Mejor que raspar:** pedir los manuales a fabricantes y distribuidores, y leer alarmas de la propia máquina (MTConnect u OPC UA) cuando el control lo permita.

## 6. Rebanadas
Cada una con prueba en rojo primero y un commit. «Contigo» indica que necesita una decisión o una persona.

| # | Rebanada | Hecho cuando | Depende de |
|---|---|---|---|
| 1 | Sin cita no hay diagnóstico completo ni borrador (H1) | Los dos casos de H1 terminan en `sin_evidencia_suficiente` | — |
| 2 | El chat no rechaza preguntas legítimas (H4) | Pasan las dos preguntas y se siguen negando aprobar, pagar y ordenar | — |
| 3 | La búsqueda encuentra lo aprobado (H2, H3) | Las consultas de H2 y H3 recuperan la página 14 | — |
| 4 | Evaluación real (H9), **contigo** | 30 preguntas revisadas por un Técnico, corridas con el modelo | 1, 3 y clave NIM rotada (DT-83) |
| 5 | Subir PDF y varios Manuales vigentes por tipo (H7, H8) | Un PDF se sube, se aprueba y se cita sin retirar otro de distinto tipo | 3 |
| 6 | Datos técnicos con revisión lado a lado | Un intervalo aprobado aparece en el Plan con su página | 5 |
| 7 | Verificación numérica y por afirmación (H5) | Un número ausente de la cita nunca llega a la app | 1, 6 |
| 8 | Caso resuelto al cerrar el paro | Un caso confirmado se cita en la siguiente alerta parecida | 1 |
| 9 | Búsqueda por significado, en español e inglés (H6) | Una pregunta en español encuentra una página en inglés | 4 |
| 10 | Primer dominio autorizado, **contigo** | Un Manual real entra por C-11 con licencia registrada | 5 |

Las rebanadas 1 a 3 corrigen fallos actuales y no requieren decisiones de producto.

## 7. Cómo sabremos que funciona
Metas propuestas, por confirmar con la primera medición de la rebanada 4:

| Medida | Meta |
|---|---|
| Diagnósticos completos sin cita | 0 |
| Números que no están en su fuente | 0 |
| La página correcta está entre las 5 recuperadas | ≥ 90 % |
| Se abstiene cuando no hay respuesta | ≥ 95 % |
| Causa confirmada por el Técnico al cerrar | Medir tres meses antes de fijar meta |

## 8. Riesgos y límites
- Aprobar cansa: un Técnico puede aprobar sin leer. Por eso se revisan datos sueltos con su página, no documentos enteros.
- Un PDF escaneado o una tabla compleja puede extraerse mal; se marca y no se aprueba en bloque. OCR queda para después.
- Un Manual aprobado puede ser de otra variante; la app debe mostrar a qué aplica.
- El diagnóstico sigue siendo apoyo a la decisión, no una probabilidad de falla (ADR 0051).

## 9. Decisiones del responsable
1. ¿Se acepta «Manual propio, planta y fabricante autorizado» en lugar de minería web?
2. ¿Dónde correrán conocimiento e ingesta? El plan gratuito de Render tiene 512 MB. Mientras tanto, las mejoras de Manuales solo se verían en la pila local.
3. ¿Quién revisa las 30 preguntas y los términos del primer fabricante?

Al aprobarla: ADR nuevo para Dato técnico y Caso resuelto, enmienda del ADR 0045 (varios Manuales y carga de PDF) y términos nuevos en `CONTEXT.md`.
