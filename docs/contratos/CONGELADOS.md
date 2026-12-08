# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `5e942b954ad1b757e9ee724536819aedb4192cfc47b4019181fc05979944faa5` |
| `docs/contratos/ms-agentes.openapi.json` | `6810ebca8a423f437bd654329cdaec3204babadad5e8a87d29e84d23faff19d5` |
| `docs/contratos/ms-prediccion.openapi.json` | `ec77c7a88eb5c1df96f84f663c55c1cecda3cb1ad3614c2d732d20f92a6db32f` |
| `docs/contratos/ms-telemetria.openapi.json` | `c506eadae2f20d63ed12535f2e9a7888bd4b79b996394b1d4a48afbf3deb5ba5` |
