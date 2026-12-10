# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `d1ea43962db9a071f19d01821895c2fee92693325a5eb2d44b1f00f44666cd1e` |
| `docs/contratos/ms-agentes.openapi.json` | `8a848bbf52e98d9c8f7da9653ed683efd74b6bfd0371704e5fa61e99c9b6609e` |
| `docs/contratos/ms-prediccion.openapi.json` | `ec77c7a88eb5c1df96f84f663c55c1cecda3cb1ad3614c2d732d20f92a6db32f` |
| `docs/contratos/ms-telemetria.openapi.json` | `c506eadae2f20d63ed12535f2e9a7888bd4b79b996394b1d4a48afbf3deb5ba5` |
