# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `0d2da1a4c8b69192068b9c9760bade410fa64cc5409c577bba387726e612648f` |
| `docs/contratos/ms-agentes.openapi.json` | `03edc906522d6e2878f54837b371e7b04ad6adf513d410a7956af06890875fd4` |
| `docs/contratos/ms-prediccion.openapi.json` | `e6cb55043a3b0ccc003c14482711b9e5766207b25f29b15c90f12198d4af591d` |
| `docs/contratos/ms-telemetria.openapi.json` | `c5c88d2b92bf81c668cb966af03f314a4df2f139ce6fe20b0f2cae18e76e4136` |
