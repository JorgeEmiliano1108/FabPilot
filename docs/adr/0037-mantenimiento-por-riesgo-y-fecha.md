# Mantenimiento sugerido por riesgo y fecha

Estado: aceptada (2026-11-27).

Se genera una sugerencia de mantenimiento cuando se cumple un intervalo desde `fecha_compra` o desde el último paro planificado, ajustado por el `Nivel de riesgo` vigente: alto reduce el intervalo a la mitad, medio a tres cuartas partes, bajo lo deja completo. El servicio es idempotente por máquina y fecha sugerida. Se usa `Nivel de riesgo` de `CONTEXT.md` (bajo/medio/alto derivado de la última Alerta), no probabilidad de falla; la fecha de compra ya existe en `Maquina`. Alternativa descartada: programación por probabilidad calibrada, que el modelo no ofrece y ADR 0013 prohíbe presentar como tal.
