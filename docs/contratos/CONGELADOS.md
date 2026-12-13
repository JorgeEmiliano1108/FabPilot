# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `d68bfa6d93525e2d52a68c5609eba7e30272343707f36c623999c90418d896e0` |
| `docs/contratos/ms-agentes.openapi.json` | `8a848bbf52e98d9c8f7da9653ed683efd74b6bfd0371704e5fa61e99c9b6609e` |
| `docs/contratos/ms-prediccion.openapi.json` | `ec77c7a88eb5c1df96f84f663c55c1cecda3cb1ad3614c2d732d20f92a6db32f` |
| `docs/contratos/ms-telemetria.openapi.json` | `1f78c607588f4d49d9e0ff367692085fd23d3db4055d3f0cb097c71b689690fc` |
