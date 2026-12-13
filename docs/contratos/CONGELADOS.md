# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `606b0ce8654bb0bc0348910c0352942c13ddcec0a64cef5509fb48b893e7b2fd` |
| `docs/contratos/ms-agentes.openapi.json` | `cfd349ab70a42330363452fa6676dbd3ef0684123ba030c9b81ceb39fade7b5c` |
| `docs/contratos/ms-prediccion.openapi.json` | `4d0b59f14e152f373f2390447c3047f6a68af200a996ee7bc2c3b0e5640de362` |
| `docs/contratos/ms-telemetria.openapi.json` | `0cce2d8b9a4c89c7dd1e84c3136098e53c2a7aa3b1c5da792250ee4d9dae739c` |
