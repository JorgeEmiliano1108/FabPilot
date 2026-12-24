# R-05 es el Vigilante de la aplicación, no el dueño de una PYME

Estado: aceptada (2026-11-30). El nombre «Vigilante» lo sustituye el ADR 0068 (2026-12-24): Administrador de la aplicación.

**Contexto.** El código y la Matriz llamaban "Operador de plataforma" a R-05 y le prohibían ver datos de negocio. El producto necesita una persona que vigile la aplicación: crear PYMES y usuarios, registrar maquinaria y ver el estado y las bitácoras de cada componente. R-01 es el Administrador **de su PYME** y no debe confundirse con ese vigilante.

**Decisión.**
1. R-05 pasa a llamarse **Vigilante de la aplicación**. El código `R-05` no cambia; solo cambia la etiqueta y el significado documentado.
2. El Vigilante ve un **panel operativo** con salud de componentes, bitácoras enmascaradas y formularios de alta de PYME, usuario y máquina. No ve paros, causas, montos ni diagnósticos de otras PYMES.
3. La opción **Interfaz Técnico** abre una vista **de solo lectura** de la pantalla del técnico con **datos de ejemplo** claramente marcados; al pulsar **Volver al panel** se regresa al panel sin cambiar de rol. No se emite un token R-04 y el Vigilante no ejecuta acciones como técnico.
4. Cada alta y cada entrada/salida de la vista técnica quedan en una bitácora de plataforma de solo inserción.

**Riesgo aceptado.** El panel ve datos de todas las PYMES solo en forma de salud y bitácoras sin información personal. Un error de permiso podría exponerlos: se mitiga con denegación por defecto, prueba de denegación por rol en cada ruta y enmascarado antes de mostrar.

**Alternativas descartadas.** Reutilizar R-01 (mezcla dos responsabilidades y rompería el aislamiento); dar al Vigilante un token de técnico real (elevación de privilegios); mostrar datos de negocio reales en la vista técnica (contradice el alcance acordado).
