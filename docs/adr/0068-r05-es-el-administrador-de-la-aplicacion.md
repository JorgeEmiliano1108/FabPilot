# R-05 es el Administrador de la aplicación

Estado: aceptada (2026-12-24). Sustituye el nombre que fijó el ADR 0042 y precisa el reparto del ADR 0065.

**Contexto.** El responsable del producto decidió que la app tiene dos roles, Técnico y Administrador, y que «vigilante» no debe existir. R-05 aparecía con tres nombres: Vigilante, Operador de plataforma y administrador de la aplicación. Además, `admin@demo` era un segundo Técnico.

**Decisión.**
1. R-05 se llama **Administrador de la aplicación** («Administrador» en la app). El código `R-05` y su aislamiento no cambian: no pertenece a ninguna PYME.
2. **El Técnico (R-04)** opera su PYME: máquinas, paros, alertas, borradores, catálogo, bitácora, historial, informe, tablero, notificaciones y envío al Buzón.
3. **El Administrador (R-05)** cuida la plataforma: salud de componentes, logs, eventos, ejecuciones del Asistente, bitácora de la plataforma, lectura del Buzón y altas de PYMES, usuarios y máquinas. Las altas de usuarios son solo suyas: la Matriz §6.1 las atribuía al Técnico, pero nunca existió esa función.
4. El Administrador **no ve datos de negocio**. Las ejecuciones del Asistente dejan de incluir la causa probable, que el ADR 0042 ya excluía.
5. En la demo, `admin@demo.fabpilot.mx` es el Administrador. `vigilante@demo.fabpilot.mx` se borra o, si la bitácora la cita, se desactiva.

**Consecuencias.** `GET /api/observacion/v1/pymes/` devuelve id y nombre para elegir la empresa en un alta. Los documentos fechados conservan el nombre de entonces.

**Enmienda (2026-12-24, DT-135).** El Administrador desactiva y reactiva cuentas ajenas. Desactivar corta de inmediato los tokens de acceso y de refresco, y reactivar no los revive: cada token lleva la versión de sesión de su cuenta. Nadie cambia su propia cuenta, así que siempre queda un Administrador activo. También restablece la contraseña de una cuenta ajena con una temporal que escribe y entrega en persona (no hay envío de correo); corta sus sesiones y la contraseña nunca se registra.

**Enmienda (2026-12-26, DT-149).** `DEMO_CLAVE` sirve para crear las cuentas de la demo; a partir de ahí la clave vive solo en la base y un arranque no la toca ni reactiva una cuenta desactivada. Antes, cada despertar del servidor la sobrescribía y deshacía lo que hiciera el Administrador. Recuperación sin consola: `DEMO_RESTABLECER_CLAVE=true`, desplegar y quitarla; aplica `DEMO_CLAVE`, reactiva las dos cuentas demo y corta sus sesiones. Cambiar la contraseña propia sigue sin existir.

**Enmienda (2026-12-26, DT-144).** Cada persona cambia su contraseña (`POST /api/v1/auth/clave/`): pide la actual, cuenta los fallos para el mismo bloqueo del acceso, cierra las demás sesiones y entrega tokens nuevos. Un despliegue sin demo crea su primer Administrador desde `ADMIN_INICIAL_CORREO` y `ADMIN_INICIAL_CLAVE`, solo si no hay ninguno; con la clave temporal la API solo atiende su perfil y el cambio. Las cuentas de la demo son compartidas: ni se les exige ni se les permite cambiarla. Restablecer la contraseña de una cuenta ajena no obliga todavía a cambiarla.
