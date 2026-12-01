# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `14064a8a289f9b6e67078bf60b515512030c674d8e88e9679306087d92b4902b` |
| `docs/contratos/ms-agentes.openapi.json` | `db8eb5ae9b58e6dac08bdbd4840068f2403378477cbb63d3a2a5cdd4ddaf18a6` |
| `docs/contratos/ms-prediccion.openapi.json` | `23d148ed6e414bf80f034bd63c7891abc6bdf0463ac9d1008311b4ae4b7efc78` |
| `docs/contratos/ms-telemetria.openapi.json` | `c506eadae2f20d63ed12535f2e9a7888bd4b79b996394b1d4a48afbf3deb5ba5` |
