# Decisiones del responsable — registro (2026-11-22)

El responsable aceptó las recomendaciones del resumen ejecutivo (`/home/paul/.opencode/plan/resumen-ejecutivo-fabpilot.md`). Se registran aquí con su justificación para que un auditor futuro no las re-sugiera.

| ID | Decisión | Justificación |
|---|---|---|
| **G-2** | Baseline oficial = `area/observabilidad` (77927ba) | Contiene S0–S4 verificados; `main` (6238c4d) va 32 commits por detrás y marca como «hechas» deudas cuyo código no tiene. Mantenerla evita re-hacer trabajo y da una sola fuente de verdad. |
| **G-1 — HECHA** (`f0aa1ec`) | Integrar `demo/piloto` (que incluye `area/observabilidad` + los slices) en `main` con `git merge --no-ff`; verificar `ci-local.sh` en verde | Es el bloqueo raíz: mientras `main` esté desfasado, cualquier despliegue desde él miente sobre su seguridad. Destraba G-3. **No se toca** el trabajo sin commitear de `/home/paul/FabPilot` (config de otra herramienta: `.claude/`, `Modelfile.opencode`, `AGENTS.md`); se deja a la vista del responsable. |
| **D-19 / DT-48** | Mantener **8443** en el piloto y documentarlo como riesgo aceptado | Publicar 443 sin root exige `net.ipv4.ip_unprivileged_port_start` (ADR 0004) y no hay dominio real [Supuesto]; no hay ganancia funcional para el piloto. Cierra DT-48 sin infraestructura nueva. |
| **D-05 — DECIDIDA (2026-11-23)** | Proveedor del Asistente de IA: **Qwen3-4B en cuantización Q4_K_M**, servido en el servidor propio tras un endpoint compatible con `/v1/chat/completions` (ADR 0026) | El responsable eligió modelo local para que las lecturas de planta no salgan a terceros. 4B Q4_K_M cabe holgadamente en 6 GiB y no exige toolkit de NVIDIA para el adaptador (puede correr en CPU). D-32 sigue abierta: selección de hardware/runtime, no elección de modelo. |
| **D-35 / DT-08** | Mantener **HTTP en la red interna** `app` hasta el Sprint 12; riesgo aceptado por escrito | Red `Internal=true`, ningún servicio publica puertos al host (solo el proxy 8443, RNF-01) y TLS ya termina en el proxy. mTLS exige PKI y tocar 5 clientes `httpx`; es reversible. **Revisar** si el despliegue pasa a host compartido o varias plantas, o antes de recibir datos reales (condición 8 de la puerta). |
| **D-36** | S9 añade campos de ficha técnica y `Componente` con migración (ADR 0027) | La ampliación del PRD pide tipo, marca, modelo, piezas y longevidad; sin esquema esos datos no existen y el Asistente de IA tendría que inventarlos. El alcance original S1–S8 se mantiene sin cambios de esquema; la Longevidad se calcula en el dominio, no en el modelo. |
| **Regla de alerta (ADR 0014)** | Una alerta por **episodio**, no por ciclo de 15 min | Con lotes cada 15 min, «por ciclo» daría ~96 alertas/día por máquina y una avalancha de diagnósticos; `CONTEXT.md` da a cada Alerta un único Diagnóstico. Decidida por el responsable el 2026-11-22; implementada en `ms_prediccion.dominio.episodios` con 9 pruebas y dos mutaciones. |
| **DT-68 — HECHA** (`98ee9fc`) | Añadir `uuid_cliente` generado en el dispositivo a cada lectura (RF-13 aplicado a lecturas) | La marca de tiempo **no identifica** una lectura: dos lecturas pueden compartir instante (lo demostró el test de contrato). Un id de dispositivo hace la idempotencia real y cierra S-8. Implementado con `on_conflict_do_nothing` en C-08 y validación obligatoria en `/ingesta`. |

## Consecuencias en el tablero de deuda

- DT-48: de **Bloqueada** a **Hecha** (riesgo aceptado por escrito).
- D-05: de **Diferida** a **Decidida** (Qwen3-4B Q4_K_M local, ADR 0026); D-32 queda como decisión de hardware.
- DT-08: de **Parcial** a **Hecha** (D-35 acepta HTTP interno; defensa compensatoria verificada en `modo_de_produccion.sh`).
- DT-68: de **Parcial** a **Hecha** (uuid de dispositivo implementado y mutado).
- DT-33: sigue **Parcial** (la mutación automatizada C-6 está hecha con 8 mutaciones —2 de Longevidad—; faltan las otras rebanadas de la propuesta de arquitectura).
- G-3 (publicar `main` + CI de GitHub): queda **para el responsable**; el hook `block-dangerous-git.sh` bloquea `git push` y no se va a eludir.

## Comprobaciones solo de pila viva (DT-81)

Estos scripts **no corren en CI**: exigen contenedores en ejecución, interfaces de red o herramientas de sistema (`nmap`, `ss`, `ip`). Se ejecutan manualmente sobre la pila desplegada; `ci-local.sh` cubre su configuración estática donde aplica.

- `pruebas/seguridad/p_s09_puertos.sh`: escaneo de puertos desde la interfaz de red.
- `pruebas/seguridad/p_s12_contenedores.sh`: `podman ps` / `podman inspect` de los contenedores vivos.
- `pruebas/seguridad/aislamiento_bd.sh`, `claves_de_servicio.sh`, `falsificacion_jwt.sh`: requieren servicios y base en marcha.

## Verificación de lo implementado en esta sesión

- `pruebas/ci-local.sh`: 19 etapas en verde.
- Núcleo 456 passed · telemetría 113 · predicción 94 · agentes 169+4 xfail · simulador 6 · app 183 · libs 37.
- Mutación automatizada: 8 mutaciones versionadas, todas detectadas (6 en C-03 y 2 en la Longevidad de C-04); los no-ops se rechazan.
