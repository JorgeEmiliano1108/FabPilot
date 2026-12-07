# Privacidad y datos de una planta (PL-34; puerta de datos reales, condición 3)

Estado: borrador del 2026-11-14 para revisión del responsable. **No es asesoría legal.** La normativa aplicable y el texto final del aviso los confirma la PYME con su asesor (Supuesto: no se verificó ninguna ley en este repositorio). Fuentes técnicas: `arquitectura/datos.md` §5 y §6, Matriz §6 y RNF-06.

## 1. Qué datos hay y dónde están

| Dato | Personal | Dónde vive | Quién lo ve | Sale del servidor |
|---|---|---|---|---|
| Nombre, correo, rol de cada persona | Sí | C-07 (`cuentas_usuario`); el correo solo como hash en intentos de acceso y en el registro | R-01 gestiona; cada persona ve su nombre, rol y PYME (`GET /api/v1/auth/yo/`) | No (RNF-06: ni al modelo ni a las trazas) |
| Contraseña | Sí | C-07, solo como hash | Nadie | No |
| Quién decidió o registró algo (`creado_por`, bitácora) | Sí (identificador) | C-07 (`ordenes`, `bitacora`) | R-01 lee la bitácora | No |
| Paros: causa en texto libre | Puede contener nombres | C-07 (`paros`) | Roles con acceso al paro | Al modelo solo como dato no confiable y enmascarado (RNF-06); con ADR 0019, a un modelo interno |
| Máquinas, umbrales, montos, borradores | No (de negocio) | C-07 | Por PYME (RF-02) | Solo identificadores y datos técnicos |
| Lecturas de sensores y puntajes | No | C-08 | Por PYME | No |
| Respaldos cifrados | Contienen todo lo anterior | Fuera del contenedor, `~/respaldos-fabpilot` por defecto (0700) | Quien tenga el archivo **y** la clave | No |

## 2. Derechos de las personas (acceso, rectificación, cancelación y oposición)

Estado técnico real al 2026-11-14:

| Derecho | Cómo se atiende hoy | Brecha |
|---|---|---|
| Acceso | Una persona ve su nombre, rol y PYME; no hay exportación de todo lo que el sistema guarda de ella | Sin procedimiento ni endpoint de exportación (por decidir) |
| Rectificación | R-01 gestiona usuarios por el admin de Django (deshabilitado por defecto, ADR 0010) | No hay pantalla ni endpoint |
| Cancelación | **No se puede borrar un usuario con historial**: sus decisiones y la bitácora apuntan a él con claves protegidas, y la bitácora es de solo inserción (P-S08) | Falta una regla de anonimización (conservar el hecho, quitar nombre y correo) y su prueba |
| Oposición | Desactivar la cuenta (`is_active`) impide acceder y conserva el historial | Sin procedimiento escrito |

## 3. Retención y respaldo (decisión D-30, fijada el 2026-12-06)

| Decisión | Valor acordado | Evidencia |
|---|---|---|
| RPO (cuánto dato se puede perder) | **24 h**: respaldo cifrado diario a las 02:17 (`fabpilot-respaldo.timer`, `Persistent=true`) | `infra/quadlet/fabpilot-respaldo.timer`, `pruebas/seguridad/respaldo_programado.sh` |
| RTO (cuánto tarda recuperar) | **4 h**: simulacro de restauración en PostgreSQL desechable; medido en 4–5 s por base el 2026-12-06 | `infra/scripts/restaurar.sh`, `docs/evidencia/fase0-backlog.md` §H2 |
| Retención de respaldos | **7 copias diarias + la primera de cada semana durante 4 semanas**; cifradas AES-256 con clave aparte | `infra/scripts/respaldar.sh` (`RESPALDO_RETENCION_DIAS`, `RESPALDO_RETENCION_SEMANAS`) |
| Bases cubiertas | `nucleo`, `telemetria`, `riesgo` y `conocimiento` | Antes solo las dos primeras: se podía perder riesgo y conocimiento sin evidencia |

Pendiente operativo: el 2026-12-06 la pila viva no tenía `postgres-riesgo` arrancado, así que el simulacro cubrió tres bases y la de riesgo queda por repetir al aplicar ADR 0055 a la pila. No se afirma lo contrario.
| Retención de datos operativos | Conservar mientras exista la máquina; purgar lecturas antiguas | `datos.md` §5 ya propone partición mensual de lecturas |
| Bitácora | Plazo legal o contractual | Lo fija la PYME; no se purga hoy |

## 4. Aviso de privacidad: contenido mínimo
Quién es el responsable (la PYME) y quién opera la plataforma; qué datos se guardan (§1); para qué (mantenimiento y auditoría); que **ningún dato sale a un proveedor externo de modelo** si se aprueba el ADR 0019; con quién se comparte (nadie); plazos de retención (§3); cómo ejercer los derechos (§2) y a quién dirigirse; cómo se notifican cambios.

## 5. Antes de importar datos reales
Condición 3 de `pruebas/datos_reales/puerta.sh`: D-30 decidida y este documento revisado. Además: la importación de RF-18 solo trae paros (sin lecturas); la columna `causa` se trata como texto no confiable y puede contener nombres, por lo que se informa a quien exporte el archivo.
