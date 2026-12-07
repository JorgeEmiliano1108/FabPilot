# Integrar `area/observabilidad` por capacidades verificables, no por linaje

Estado: **aceptada** (2026-12-05) con las enmiendas A1, A2 y A3.

**Contexto.** `area/observabilidad` divergió de `d1f3796` hace 15 commits y `area/app` acumuló 57. Un merge directo produce 33 conflictos; cherry-pick de solo dos commits deja 11. De los 33 conflictos, 19 son `app/**` y `docs/**` que `area/app` reescribió después (incluida la auditoría de accesibilidad), así que fusionarlos obligaría a rehacer trabajo ya auditado. En los 14 restantes ambas ramas añadieron comportamiento distinto: resolver por «gana una rama» perdería la auditoría o la correlación. Además, algunos cambios de `area/observabilidad` **retroceden** funcionalidad que `area/app` incorporó después (reintentos por arranque en frío, `ErrorDeCertificado`, `patch`, `getTexto`), por lo que un cherry-pick no es seguro.

**Decisión.**

1. **No fusionar el linaje de `area/observabilidad`.** Portar sus capacidades a `area/app` como rebanadas verticales, con los tests de la rama de origen como criterio de aceptación.
2. **Regla por grupo:** en `app/lib`, `app/test` y `docs`, gana `area/app` (más reciente y auditado); en `libs/seguridad_servicio`, `nucleo/nucleo_comun/registro.py`, `adaptadores/entrada/seguridad.py` y los `arranque/principal.py`, se hace **unión semántica**: se conserva el hardening actual y el comportamiento de la otra rama. Ninguna resolución borra un test de cualquiera de las dos ramas.
3. **Enmienda A1 — separar el gate.** `WP-01a` (`main` ← `area/app`) es un fast-forward de 51 commits y 0 conflictos; no puede quedar bloqueado por `WP-01b`. Se ejecutó primero y los gates quedaron verdes sobre `main`.
4. **Enmienda A2 — reducir el conjunto a lo que falta.** Ya estaban presentes en `area/app`: `X-Request-ID` en el proxy (WP-05), `INTERNET` en el manifest y la correlación en `registro.py`. No se portan de nuevo. Las cuatro capacidades portadas son: **S1** log de acceso JSON con `request_id` y sin `$request_uri`; **S2** secretos sobre `Tmpfs=/run/secrets` en los 13 quadlets y 3 scripts one-shot; **S3** firma de release con `key.properties` (nunca debug) y `API_URL` obligatoria y validada, conservando timeouts, TLS y `patch`/`getTexto`; **S4** saneado del `kid` y auditoría del `429` en `verificador.py`.
5. **Enmienda A3 — absorber, no fusionar.** Cuando `pruebas/integracion_de_ramas.sh` mida capacidades y pase, `area/observabilidad` se declara absorbida en `77927ba` y se archiva. El gate deja de medir ancestralidad: un merge exitoso no demuestra que el comportamiento se conservó.
6. Se trabaja en rama temporal, con un commit por capacidad y revert individual; nunca se reescribe historia compartida.

**Alternativas descartadas.** Merge directo con `--ours`/`--theirs` global (pierde una de las dos ramas o rehace la auditoría); cherry-pick masivo (retrocede funcionalidad y arrastra documentación); declarar `area/observabilidad` abandonada sin portar la correlación y el hardening de secretos.

**Consecuencias.** `main` contiene la app auditada desde WP-01a. Las cuatro capacidades se entregan con test que falló primero y rollback por rebanada. La firma de release ahora exige `key.properties` fuera del repositorio (ADR 0025 y `docs/operacion/firma-release.md`); el build de depuración y las pruebas siguen funcionando sin esa clave.
