# Guía de respuesta a incidentes

Estado: borrador del 2026-12-18 (DT-42, SI-06). El 2026-12-21 se añadió el aislamiento por PYME y se ejecutó su simulacro sobre una pila
desechable; el resto de la guía no se ha ensayado. Cada paso dice si lo cubre un script del repositorio o es una acción manual.
Nunca copies una clave, un token ni un correo en un ticket, un chat o un log.

## 1. Contener

| Qué | Cómo | Cubre |
|---|---|---|
| Apagar los agentes de IA (C-04) sin reiniciar | Escribir `false` en el archivo de `AGENTES_HABILITADOS_FILE` ([interruptor-agentes.md](../operacion/interruptor-agentes.md)); se lee en cada petición | Documentado y probado (`pruebas/seguridad/interruptor.sh`) |
| Cerrar la sesión de una persona | `POST /api/v1/auth/logout/` con su refresh: queda en la lista negra. El acceso ya emitido vale hasta 15 min | Código y pruebas del núcleo |
| Deshabilitar una cuenta | Poner `is_active=False` en el usuario (`Usuario.is_active`) desde el administrador de Django, si `ADMIN_HABILITADO=true` | Manual |
| Aislar una PYME | `infra/scripts/aislar-pyme.sh <pyme_id>` (ver §1.1) | Script, pruebas y simulacro (`pruebas/seguridad/simulacro_de_aislamiento.sh`) |
| Retirar el administrador de Django | `ADMIN_HABILITADO=false` y reiniciar la unidad del núcleo | Manual |

### 1.1 Aislar una PYME

```bash
infra/scripts/aislar-pyme.sh <pyme_id>                                  # corta
infra/scripts/aislar-pyme.sh <pyme_id> --levantar <dispositivo ...>      # restablece
```

**Corta de inmediato:** el acceso y el refresco de sus personas, los accesos ya emitidos, su entrada al administrador, los tokens de
servicio que actúan sobre ella y sus dispositivos en C-06. Sus máquinas salen del lote de riesgo y de la cola de diagnósticos. Revoca
además todos sus refresh, así que al levantar el corte cada persona vuelve a identificarse.

**No hace:** no borra ni cambia datos; el webhook de Stripe y las notificaciones internas de mantenimiento siguen registrándose. Los
dispositivos solo vuelven si los nombras (el script imprime la orden exacta al cortar): uno que estaba retirado antes no revive.
Si la contraseña de alguien está comprometida, cámbiala antes de levantar. Eventos en el logger `seguridad`: `pyme_aislada`,
`pyme_restablecida` y el 401 `pyme_aislada` de cada servicio rechazado.

## 2. Rotar secretos

| Secreto | Cómo |
|---|---|
| Clave del modelo de lenguaje (NIM) | `infra/scripts/rotar-nim.sh` ([rotacion-nim.md](../operacion/rotacion-nim.md)); la clave entra solo por stdin |
| Par Ed25519 de una cuenta de servicio (SA-01…SA-03) | Borrar **los dos** Podman secrets del par (`jwt_saXX_privada` y `jwt_saXX_publica`) con `podman secret rm` y ejecutar `infra/scripts/secretos.sh`, que crea el par nuevo; reiniciar las unidades que lo montan (tabla de [ADR 0006](../adr/0006-token-de-servicio-jwt.md)) |
| Contraseñas de PostgreSQL y claves de Django | `podman secret rm` del secreto y `infra/scripts/secretos.sh`; la contraseña de la base debe cambiarse también dentro de PostgreSQL. **No hay script que lo haga junto**: es una acción manual |
| Frase del respaldo | Se guarda fuera del repositorio ([`respaldar.sh`](../../infra/scripts/respaldar.sh)); rotarla exige volver a cifrar los respaldos |

Tras rotar: `pruebas/smoke_test.sh` (solo lectura) y `infra/scripts/verificar-host.sh`.

## 3. Investigar

1. Buscar por `X-Request-ID` en los logs JSON del núcleo y de los servicios; el logger `seguridad` registra accesos fallidos, bloqueos,
   refresh reutilizado y todos los 401, 403 y 429 (DT-54). El correo no aparece en claro: solo su huella.
2. Revisar el panel de componentes y la Bitácora de la PYME afectada.
3. Conservar los logs antes de reiniciar nada.

## 4. Recuperar

Restaurar con [`restaurar.sh`](../../infra/scripts/restaurar.sh) desde un respaldo cifrado (RPO y RTO: `docs/operacion/`); la restauración
se verifica con los conteos que guarda `respaldar.sh`. Después, regenerar los tokens de servicio y avisar a las personas afectadas.

## 5. Cerrar

Registrar la causa y la corrección en `docs/deuda-tecnica.md` (con prueba) y añadir lo aprendido a esta guía. Si afecta a datos
personales, el responsable decide el aviso a la PYME y a la autoridad competente [Supuesto: depende de la jurisdicción].

## Brechas conocidas de esta guía

- La rotación de contraseñas de PostgreSQL no está automatizada.
- Falta que el responsable confirme el canal de reporte de `SECURITY.md`.
