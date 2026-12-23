# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos de T0 y el de `ms-conocimiento` (DT-124, 2026-12-22) quedan congelados. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `8ea2a13b1b4b810125f65ec0bf2a5f77c67c8a233107b795984c511b0413dc62` |
| `docs/contratos/ms-agentes.openapi.json` | `03edc906522d6e2878f54837b371e7b04ad6adf513d410a7956af06890875fd4` |
| `docs/contratos/ms-conocimiento.openapi.json` | `d26355bbeb68ba6d4fbce30832e7aa18f7a3cb971b5070dea1bac628d9d2a75d` |
| `docs/contratos/ms-prediccion.openapi.json` | `e6cb55043a3b0ccc003c14482711b9e5766207b25f29b15c90f12198d4af591d` |
| `docs/contratos/ms-telemetria.openapi.json` | `1daf8afa6271d3bfd2a363d83cf43ac798384f3b7f5e18e979e7f88f052b85eb` |
