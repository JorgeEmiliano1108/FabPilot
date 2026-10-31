# Monorepo con carpetas y capas hexagonales en español

Estado: aceptada

**Contexto.** La Matriz §2.3 fija las carpetas `dominio`, `puertos`, `adaptadores/entrada`, `adaptadores/salida` y `arranque`; el README del proyecto usa nombres en inglés (`domain`, `ports`...). Prevalece la Matriz. Un solo desarrollador mantiene nueve componentes.

**Decisión.** Un monorepo: `app/` (C-01), `nucleo/` (C-03), `servicios/ms-telemetria|ms-prediccion|ms-agentes` (C-06, C-05, C-04), `simulador/` (C-09), `infra/` (C-02, C-07, C-08, redes y secretos), `pruebas/` y `docs/`. Cada componente fija sus dependencias con su propio lockfile.

**Consecuencias.** Un solo `Makefile` y una sola integración continua. Los nombres en español se reflejan en los imports (`from ms_telemetria.dominio ...`).

**Alternativas descartadas.** Un repositorio por servicio: multiplica la integración continua y los lockfiles sin un equipo que lo justifique. Nombres en inglés del README: contradicen la fuente de mayor autoridad.
