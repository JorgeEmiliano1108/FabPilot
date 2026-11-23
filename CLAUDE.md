# FabPilot

Contexto del producto, arquitectura y reglas: `README.md`. Índice de documentación: `docs/README.md`. Si dos documentos se contradicen, manda `docs/MATRIZ_TRAZABILIDAD.md`. La deuda técnica está registrada en `docs/deuda-tecnica.md`.

## Agent skills

### Issue tracker

Los issues y PRD viven como Markdown local en `/home/paul/FabPilot/.scratch/<feature>/` (fuera de los worktrees; no se versionan). Ver `docs/agents/issue-tracker.md`.

### Triage labels

Vocabulario predeterminado de cinco roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), registrado en la línea `Status:` de cada issue. Ver `docs/agents/triage-labels.md`.

### Domain docs

Contexto único: `CONTEXT.md` y `docs/adr/` en la raíz. Ver `docs/agents/domain.md`.

## Flujo de ramas

Una rama y un worktree por área, todos creados desde `main` en `/home/paul/FabPilot-worktrees/<área>` (`git worktree add -b area/<área> <ruta> main`). Cada rama modifica solo sus carpetas; los cambios que cruzan áreas se hacen en la rama del área principal y se integran con `git merge --no-ff area/<área>` desde el worktree principal. El remoto `origin` existe, pero `.claude/hooks/block-dangerous-git.sh` bloquea `git push`: publicar es responsabilidad del responsable del sistema con su propia autenticación.

| Rama | Carpetas |
|---|---|
| `area/app` | `app/` |
| `area/nucleo` | `nucleo/` |
| `area/servicios` | `servicios/` |
| `area/simulador` | `simulador/` |
| `area/infra` | `infra/`, `.github/` |
| `area/pruebas` | `pruebas/` |
| `area/docs` | `docs/`, `README.md`, `CONTEXT.md`, `DESIGN.md`, `CLAUDE.md`, `.claude/` |

Commits: Conventional Commits en español, `tipo(área): resumen`, con tipo en {feat, fix, docs, test, refactor, chore, ci, build} y área en {app, nucleo, servicios, simulador, infra, pruebas, docs, repo}.
