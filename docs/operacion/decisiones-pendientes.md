# Decisiones del responsable — registro (2026-11-22)

El responsable aceptó las recomendaciones del resumen ejecutivo (`/home/paul/.opencode/plan/resumen-ejecutivo-fabpilot.md`). Se registran aquí con su justificación para que un auditor futuro no las re-sugiera.

| ID | Decisión | Justificación |
|---|---|---|
| **G-2** | Baseline oficial = `area/observabilidad` (77927ba) | Contiene S0–S4 verificados; `main` (6238c4d) va 32 commits por detrás y marca como «hechas» deudas cuyo código no tiene. Mantenerla evita re-hacer trabajo y da una sola fuente de verdad. |
| **G-1 — HECHA** (`f0aa1ec`) | Integrar `demo/piloto` (que incluye `area/observabilidad` + los slices) en `main` con `git merge --no-ff`; verificar `ci-local.sh` en verde | Es el bloqueo raíz: mientras `main` esté desfasado, cualquier despliegue desde él miente sobre su seguridad. Destraba G-3. **No se toca** el trabajo sin commitear de `/home/paul/FabPilot` (config de otra herramienta: `.claude/`, `Modelfile.opencode`, `AGENTS.md`); se deja a la vista del responsable. |
| **D-19 / DT-48** | Mantener **8443** en el piloto y documentarlo como riesgo aceptado | Publicar 443 sin root exige `net.ipv4.ip_unprivileged_port_start` (ADR 0004) y no hay dominio real [Supuesto]; no hay ganancia funcional para el piloto. Cierra DT-48 sin infraestructura nueva. |
| **D-05/D-32 — DIFERIDA** | Ola 3 (modelo) **diferida** hasta que se decida GPU/CPU/proveedor; se registra como deuda, no como olvido | Toda la Ola 3 (M-1…M-5) está bloqueada por esta decisión; hoy el sistema usa un placeholder y ms-agentes tiene 4 xfail. Sin fecha o decisión, la deuda crece silenciosa. El plan B es CPU o proveedor externo (reabrir D-05). |
| **DT-68 — HECHA** (`98ee9fc`) | Añadir `uuid_cliente` generado en el dispositivo a cada lectura (RF-13 aplicado a lecturas) | La marca de tiempo **no identifica** una lectura: dos lecturas pueden compartir instante (lo demostró el test de contrato). Un id de dispositivo hace la idempotencia real y cierra S-8. Implementado con `on_conflict_do_nothing` en C-08 y validación obligatoria en `/ingesta`. |

## Consecuencias en el tablero de deuda

- DT-48: de **Bloqueada** a **Hecha** (riesgo aceptado por escrito).
- DT-68: de **Parcial** a **Hecha** (uuid de dispositivo implementado y mutado).
- DT-33: sigue **Parcial** (la mutación automatizada C-6 está hecha; faltan las otras rebanadas de la propuesta de arquitectura).
- G-3 (publicar `main` + CI de GitHub): queda **para el responsable**; el hook `block-dangerous-git.sh` bloquea `git push` y no se va a eludir.

## Verificación de lo implementado en esta sesión

- `pruebas/ci-local.sh`: 16 etapas en verde.
- Núcleo 453 passed · telemetría 122 · predicción 99 · agentes 174+4 xfail · simulador 6 · app 172 · libs 37.
- Mutación automatizada: 6 mutaciones versionadas, todas detectadas; los no-ops se rechazan.
