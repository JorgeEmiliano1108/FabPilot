# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `343ed69a8fa166f52a5956368d5aa206bcf8d2a6c7ff15b5bb6fca787473c363` |
| `docs/contratos/ms-agentes.openapi.json` | `8a848bbf52e98d9c8f7da9653ed683efd74b6bfd0371704e5fa61e99c9b6609e` |
| `docs/contratos/ms-prediccion.openapi.json` | `ec77c7a88eb5c1df96f84f663c55c1cecda3cb1ad3614c2d732d20f92a6db32f` |
| `docs/contratos/ms-telemetria.openapi.json` | `3d13915b5a31cee28043b7a7bed616ef8338256e554b1634ac372cc2a2ed6984` |
