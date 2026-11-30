# Observabilidad del Vigilante y valor del Asistente (30-nov-2026)

## 1. Problema resuelto

El panel marcaba como **caídos** servicios que no podía sondear desde el núcleo. Eso confundía "no pudimos medirlo" con "está averiado". Ahora:

- Un componente que no responde se muestra como **Sin datos recientes**, con icono y texto, no como caído.
- Cada lectura del panel guarda un evento por componente como máximo cada 60 s, con `X-Request-ID`, en la tabla `EventoDeComponente` de C-07.
- Retención prevista: 7 días y tope de 2 000 filas, para no exceder los límites de Render Free.
- El Vigilante puede pulsar **Comprobar** en cada componente: la prueba es de solo lectura y devuelve un resultado en lenguaje humano.

## 2. Valor del multiagente

El Asistente convierte una alerta en un diagnóstico con evidencia citada y, si el monto lo permite, en un borrador de repuesto. Nunca aprueba, envía ni paga: la decisión sigue siendo humana.

El panel muestra ahora una pestaña **Ejecuciones** con el estado, la causa (enmascarada), el número de evidencias y la fecha de cada diagnóstico, más un conteo por estado (`completo`, `incompleto`, `sin_evidencia_suficiente`). Esa es la primera métrica operativa del Asistente; aún no es una métrica de calidad del modelo.

## 3. Evidencia

| Prueba | Resultado |
|---|---|
| `flutter analyze` / `flutter test` | Sin avisos / **213 en verde** |
| Núcleo | **574 pruebas en verde** |
| Guardas de CI y trazabilidad | Todas OK; 34 requisitos trazados |
| gitleaks | 0 fugas |
| API Render | `componentes`, `eventos`, `trazas` devuelven 200 solo a R-05; R-01/R-04 403 |
| `/trazas/` con datos reales | `{"completo":1,"incompleto":0,"sin_evidencia_suficiente":0}`, 1 traza |

Capturas en `docs/evidencia/observabilidad-2026-11-30/`: `01_componentes.png`, `02_ejecuciones.png`, `03_eventos.png`.

## 4. Límites honestos

- Telemetría no se inicia en Render (`entrypoint.sh` arranca Django, Predicción y Agentes): aparece como "Sin datos recientes", que es correcto.
- La precisión del modelo sigue sin medirse (tarjeta del modelo sin valores).
- Falta el interruptor de emergencia de C-04 (DT-44) y la evaluación de inyección con NIM real (DT-70).
- No hay todavía una corrida completa del CI de GitHub en verde.
