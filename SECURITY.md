# Política de seguridad

## Cómo reportar una vulnerabilidad

No abras un issue público. Escribe en privado al responsable del repositorio mediante **GitHub → Security → Report a vulnerability**
(aviso privado de seguridad del repositorio). [Supuesto: el aviso privado está habilitado en la configuración del repositorio; el
responsable debe confirmarlo, ver DT-42.] Incluye la versión, los pasos para reproducir y el impacto. **No incluyas** claves, tokens
ni datos de una PYME.

## Qué esperar [Supuesto: plazos propuestos, no una promesa de servicio]

| Etapa | Plazo objetivo |
|---|---|
| Acuse de recibo | 3 días hábiles |
| Primera valoración (severidad y alcance) | 7 días |
| Corrección o mitigación de una vulnerabilidad crítica o alta | 30 días |

## Alcance

Dentro: `nucleo/`, `servicios/*`, `libs/seguridad_servicio/`, `app/`, `infra/` y `simulador/`. Fuera: las dependencias de terceros
(repórtalas a su proyecto; aquí se registran con `pip-audit` y Trivy) y los entornos de otros.

## Qué hacemos al recibir un reporte

La guía de respuesta está en [`docs/seguridad/respuesta-a-incidentes.md`](docs/seguridad/respuesta-a-incidentes.md). Cada hallazgo
confirmado se registra en `docs/deuda-tecnica.md` con su evidencia, y se cierra solo con una prueba que lo demuestre.
