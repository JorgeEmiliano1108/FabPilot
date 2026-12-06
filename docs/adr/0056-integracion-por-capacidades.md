# Integrar `area/observabilidad` por capacidades verificables, no por linaje

Estado: propuesta (2026-12-05). Pendiente de aprobación del responsable.

**Contexto.** `area/observabilidad` divergió de `d1f3796` hace 15 commits y `area/app` acumuló 56. Un merge directo produce 33 conflictos; cherry-pick de solo dos commits deja 11. Los conflictos están en tres grupos: presentación y documentación que `area/app` reescribió después (incluida la auditoría de accesibilidad), y módulos de seguridad/correlación donde ambas ramas añadieron comportamiento distinto. Resolver por «gana una rama» perdería la auditoría o la correlación.

**Decisión propuesta.**

1. No fusionar el linaje de `area/observabilidad`. Portar sus capacidades a `area/app` como rebanadas verticales, con los tests de la rama como criterio de aceptación.
2. Regla por grupo: en `app/lib`, `app/test` y `docs`, gana `area/app` (más reciente y auditado); en `libs/seguridad_servicio`, `nucleo/nucleo_comun/registro.py`, `adaptadores/entrada/seguridad.py` y los `arranque/principal.py`, se hace una unión semántica: se conservan el hardening actual y el evento/correlación de la otra rama.
3. Ninguna resolución borra un test de cualquiera de las dos ramas. Se ejecuta la unión de suites y los scripts de seguridad tras cada grupo.
4. Se trabaja en rama temporal, con un commit por grupo y revert individual si un grupo falla. Nunca se reescribe historia compartida.
5. `pruebas/integracion_de_ramas.sh` deja de medir ancestralidad y pasa a medir capacidades: ID en el borde, log JSON con `request_id`, secretos sobre tmpfs y escritor de bitácora con correlación. La rama se declara absorbida solo cuando esas cuatro pruebas pasan.

**Alternativas descartadas.** Merge directo resolviendo por `--ours`/`--theirs` global (pierde una de las dos ramas); cherry-pick masivo sin tests compartidos; declarar `area/observabilidad` abandonada sin portar la correlación de servicios.

**Consecuencias.** Mientras no se apruebe, el gate de integración sigue rojo a propósito: es la señal de que la verdad de `main` todavía no existe.
