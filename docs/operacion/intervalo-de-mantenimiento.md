# Intervalo de mantenimiento: el supuesto de 180 días

**Estado:** supuesto aceptado y declarado (DT-87, ADR 0051 y ADR 0062). Revisión: 2026-12-12.

## Qué se supone

En Modo Básico, el Plan de mantenimiento sugiere una tarea «Revisión general» cada **180 días** desde la fecha base de la Máquina (su `fecha_compra`, o el último Paro planificado si es posterior), ajustada por Nivel de riesgo con los factores del ADR 0051:

| Nivel de riesgo | Factor | Intervalo efectivo |
|---|---|---|
| Alto | 0.5 | 90 días |
| Medio | 0.75 | 135 días |
| Bajo | 1.0 | 180 días |

Se configura con `INTERVALO_MANTENIMIENTO_DIAS` (entorno); no requiere migración.

## Qué NO es

- No es una probabilidad de falla ni un resultado del modelo de riesgo.
- No es una recomendación del fabricante: eso es una Ficha aprobada (ADR 0051), que si existe sustituye a este intervalo.
- No tiene fuente bibliográfica. Nació como valor por defecto de conveniencia y el pivote comercial lo convirtió en la promesa central del Modo Básico.

## Por qué el número importa ahora

Una PYME sin sensores no tiene otra señal: si el intervalo es demasiado corto, paga mantenimientos innecesarios y deja de confiar; si es demasiado largo, el producto no avisa a tiempo y la primera falla se lleva la confianza. El número no se valida con pruebas de software, se valida con un cliente real.

## Dueño y disparador de revisión

- **Dueño:** responsable de producto.
- **Disparador:** el primer cliente real con historial de paros suficiente para comparar el intervalo sugerido con los fallos observados; o una recomendación de fabricante incorporada como Ficha aprobada.
- **Cómo se cierra DT-87:** el dueño confirma el intervalo (o lo cambia) y queda escrito aquí con fuente, fecha y responsable.

## Evidencia en código

`nucleo/aplicaciones/mantenimiento/servicio.py` (`INTERVALO_POR_DEFECTO`, `intervalo()`) y `nucleo/aplicaciones/mantenimiento/plan.py` (`_tarea_por_defecto`). Pruebas: `nucleo/tests/test_plan_de_mantenimiento.py` y `nucleo/tests/test_mantenimiento.py`.
