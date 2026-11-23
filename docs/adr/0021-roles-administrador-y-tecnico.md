# Una PYME tiene dos roles: Administrador y Técnico

Estado: propuesta (por aprobar). La decisión D-33 se tomó el 2026-11-14 al responder «procede» a la recomendación; el ADR la deja por escrito. Reversible mientras la migración `cuentas.0003` no se aplique a la pila.

**Contexto.** La Matriz §6.1 definía cuatro roles de una PYME (R-01 Administrador, R-02 Jefe de mantenimiento, R-03 Compras, R-04 Técnico) y R-05 para el operador de la plataforma. El producto describe a dos personas por PYME de 20 a 200 empleados: el Técnico, que registra paros, y el Administrador, que configura, revisa alertas, decide borradores y consulta tablero y bitácora. Cuatro roles obligaban a diseñar cuatro navegaciones (DESIGN.md §3.2) y cuatro columnas de pruebas de denegación para una separación que una PYME pequeña no tiene.

**Decisión.**
1. Quedan **R-01 Administrador de la PYME** (reúne lo que antes tenían R-01, R-02 y R-03) y **R-04 Técnico**. **R-05** sigue fuera de la PYME y sin acceso a datos de negocio.
2. Los códigos **R-02 y R-03 se retiran**. La migración `cuentas.0003_consolidar_roles` pasa esas cuentas a R-01; no se puede revertir con fidelidad (no se sabe quién era quién) y la reversa no hace nada. Una cuenta que conservara un código retirado queda sin permisos por la denegación por defecto (probado).
3. La Matriz §6.1 pasa a tres columnas, de las que se genera `nucleo/tests/matriz_de_acceso.py` (`pruebas/permisos/generar_matriz_de_acceso.py`).

**Riesgo aceptado.** Una sola persona puede gestionar usuarios y aprobar compras: se pierde la separación de funciones que daban R-01 frente a R-02 y R-03 (A01:2025). Mitigaciones: toda decisión queda en la bitácora de solo inserción con quién y cuándo (RF-09, RF-11); el sistema nunca compra ni envía; el límite de monto de la PYME sigue revalidándose (RF-08). Si una PYME necesita separación, se vuelve a dividir con una migración nueva.

**Consecuencias.** Se actualizaron la Matriz, `README.md`, `DESIGN.md` (navegación, pantallas y personas), `arquitectura/` y las pruebas del núcleo. En la app, `r01` toma los destinos de los antiguos roles; `r02` y `r03` quedan en el enum solo para no romper pruebas viejas, sin ejecutar (Flutter sí está instalado y corre en `ci.yml` desde 2026-11-14; DT-50). Hay que **aplicar la migración a la pila** con `migrar-nucleo.sh` (con confirmación del responsable) antes de usar la imagen nueva.

**Alternativas descartadas.** Mantener los cuatro roles (más pantallas y pruebas sin una persona que las use); un rol «Administrador» con permisos configurables (más superficie de error para un MVP).
