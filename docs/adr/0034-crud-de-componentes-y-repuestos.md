# CRUD mínimo de Componente y Repuesto para el Administrador

Estado: aceptada (2026-11-23).

**Contexto.** RF-23 pide gestionar componentes y repuestos. El catálogo semilla (ADR 0030) necesita una vía para que R-01 apruebe y mantenga las fichas; hoy `Maquina` solo tiene nombre y umbral.

**Decisión.**
1. Operaciones: **crear, listar, editar y desactivar**. No hay borrado físico: `activo=false` (soft delete). Nada más.
2. `Componente` y `Repuesto` pertenecen a una PYME; toda consulta filtra por la PYME del token y un recurso ajeno devuelve **404** (API1:2023).
3. Campos editables por rol van en lista explícita en el serializador (API3:2023): el Técnico no puede crear, editar ni desactivar.
4. Cada cambio escribe una entrada en la **Bitácora** de solo inserción con `referencia` (`componente:12`, `repuesto:7`).
5. La UI de R-01 en Flutter usa los mismos átomos y chips que el resto (Atomic Design, ADR 0022).

**Riesgo aceptado.** Más superficie de ataque y más entradas en bitácora. Mitigación: matriz de denegación generada, validación de campos y prueba de 404 cruzado.

**Consecuencias.** Nuevos modelos, serializadores, vistas y migración en `nucleo/aplicaciones/componentes/`; contrato OpenAPI del núcleo; pruebas `test_componentes.py` y `test_matriz_de_denegacion.py`.

**Alternativas descartadas.** Borrado físico (rompe la trazabilidad); catálogo global compartido entre PYMES (rompe aislamiento); dar acceso de edición al Técnico (fuera de Matriz §6.1).
