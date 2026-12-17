# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `27102c82e438e0244b38bc04f5bc8fc452f9dc6397d88c0c1580b84560bce90e` |
| `docs/contratos/ms-agentes.openapi.json` | `03edc906522d6e2878f54837b371e7b04ad6adf513d410a7956af06890875fd4` |
| `docs/contratos/ms-prediccion.openapi.json` | `d66a4eba4392e83326f89064c5ea771cc4c0fca43a865b02e37e67b76b09f451` |
| `docs/contratos/ms-telemetria.openapi.json` | `c5c88d2b92bf81c668cb966af03f314a4df2f139ce6fe20b0f2cae18e76e4136` |
