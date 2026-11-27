# Alta de máquinas por el Administrador

Estado: aceptada (2026-11-27).

El Administrador (R-01) registra máquinas desde la app mediante `POST /api/v1/maquinas/`; el Técnico (R-04) solo consulta. Se mantiene deshabilitado el admin de Django (ADR 0010) porque dejar dos vías de alta duplicaría permisos y auditoría. El número de serie sigue siendo único por PYME y la fecha de compra no puede ser futura. `RF-14` (historial encadenado por hash) permanece diferido; esta decisión solo cubre el alta operativa.
