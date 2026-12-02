# Contratos OpenAPI congelados (T0, 2026-11-23)

Los cuatro contratos quedan congelados en T0. Cuando un cambio de T2, T15, T16 o T17 modifique un contrato, se actualiza el OpenAPI y este archivo **en el mismo commit**. `pruebas/contratos_congelados.sh` verifica los hashes y falla si hay deriva.

| Archivo | SHA-256 |
|---|---|
| `docs/contratos/nucleo.openapi.yaml` | `f49d1c044982d43dc991734f54d05b7569a01e83c6ecfb70eedc372df4db0a5d` |
| `docs/contratos/ms-agentes.openapi.json` | `b7bc6f6d6a101b39d9fb3bea7215851ff2d5cae31c3a34c203353b91036c9004` |
| `docs/contratos/ms-prediccion.openapi.json` | `23d148ed6e414bf80f034bd63c7891abc6bdf0463ac9d1008311b4ae4b7efc78` |
| `docs/contratos/ms-telemetria.openapi.json` | `c506eadae2f20d63ed12535f2e9a7888bd4b79b996394b1d4a48afbf3deb5ba5` |
