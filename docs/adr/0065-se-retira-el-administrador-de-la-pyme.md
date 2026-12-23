# En una PYME solo queda el Técnico

Estado: aceptada (2026-12-22). Sustituye al ADR 0021.

**Contexto.** El responsable del producto decidió que los roles de la app son el administrador de la aplicación (R-05, Vigilante) y el Técnico, y que lo que hacía el Administrador de la PYME (R-01) recaiga en el Técnico.

**Decisión.**
1. Se retira **R-01**. **R-04 Técnico** recibe todos sus permisos: máquinas, catálogo, manuales, corregir e importar paros, decidir borradores, pagos de prueba, tablero, cola Hoy, notificaciones y bitácora completa.
2. La migración `cuentas.0005_retirar_administrador_de_pyme` pasa las cuentas R-01 a R-04. No se revierte con fidelidad; para volver atrás se usa el respaldo previo.
3. En la app, el Técnico tiene la barra Hoy · Máquinas · Paros · Borradores · Bitácora y sigue arrancando en Paros, porque registrar un paro funciona sin conexión (RF-13).

**Riesgo aceptado.** Desaparece la separación entre quien registra y quien decide: un Técnico puede crear un borrador y aprobarlo él mismo, incluido su pago de prueba (A01:2025). Siguen vigentes la aprobación humana (ningún agente ni cuenta de servicio aprueba), el límite de monto de la PYME, la bitácora de solo inserción con quién y cuándo, y que el sistema nunca compra ni envía. Si una PYME necesita separar funciones, se crea un rol nuevo con su migración.

**Consecuencias.** La Matriz §6.1 pasa a dos columnas y de ella se generan las pruebas de denegación. Las APK anteriores muestran al Técnico el menú reducido hasta reconstruirlas. La cuenta `admin@demo` se conserva como segundo Técnico de la demo. Los documentos fechados (ADR anteriores, evidencias, planes) mencionan R-01 como era entonces.
