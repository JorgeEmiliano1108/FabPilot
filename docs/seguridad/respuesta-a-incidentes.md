# Respuesta a incidentes (runbook)

Complemento de `SECURITY.md`. Cubre los cuatro escenarios de DT-42: **aislar una PYME**, **rotar secretos**,
**rotar claves de servicio** y **revocar refresh**. Todo se ejecuta con Confirmación escrita y ventana acordada;
 primero `infra/scripts/respaldar.sh` y etiqueta de retroceso (`:previo-<incidente>`).

## 0. Preparación (antes de tocar nada)

```bash
infra/scripts/respaldar.sh                    # cifrado, fuera del contenedor; guarda ruta y conteos
for c in nucleo proxy ms-telemetria ms-prediccion ms-agentes simulador; do
  podman tag localhost/fabpilot-$c:dev localhost/fabpilot-$c:previo-incidente
done
git rev-parse HEAD                            # regístralo en el informe
```

---

## 1. Aislar una PYME sin parar la plataforma

El gestor obligatorio `nucleo_comun.pyme.PymeManager` exige `.de(pyme)`: **toda consulta sin PYME lanza
`ConsultaSinPyme`**. Para congelar el acceso de una PYME sospechosa se desactiva su usuario, no se borra su datos:

```bash
# Con el rol de migraciones (tiene UPDATE en cuentas; svc_django también, pero sin DELETE):
podman run --rm --network datos-nucleo --read-only --cap-drop=ALL \
  --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
  --secret django_secret_key,target=/run/secrets/django_secret_key \
  --secret pg_nucleo_mig,target=/run/secrets/db_password \
  -e DJANGO_SECRET_KEY_FILE=/run/secrets/django_secret_key \
  -e DB_HOST=postgres-nucleo -e DB_NAME=nucleo -e DB_USER=migraciones_nucleo \
  -e DB_PASSWORD_FILE=/run/secrets/db_password \
  localhost/fabpilot-nucleo:dev python manage.py shell -c \
  "from aplicaciones.cuentas.models import Usuario; Usuario.objects.filter(pyme_id=<ID>).update(is_active=False)"
```

Verificación: un token de esa PYME debe recibir 401/403 en `/api/v1/*` (`test_roles_y_permisos.py`).

## 2. Rotar secretos de Podman (Django, BD, TLS)

`infra/scripts/secretos.sh` es idempotente y **no reemplaza** secretos existentes. Rotar es un acto explícito:

```bash
podman secret rm django_secret_key
podman secret rm django_signing_key
infra/scripts/secretos.sh                     # recrea ambos con valor aleatorio nuevo
systemctl --user restart django
```

Haz lo mismo con `pg_nucleo_*` / `pg_telemetria_*` si se sospecha la BD: **los tres roles** (super, svc, mig) se
rotan juntos; actualiza primero el secreto y reinicia PostgreSQL y el servicio. Para `tls_key`, regenera el par con
el comando de `infra/scripts/secretos.sh` y reinicia `proxy`.

**Regla de clave partida:** `django_secret_key` (sesiones) y `django_signing_key` (JWT) se rotan por separado; nunca
reutilices el mismo valor. Verificado por `nucleo/tests/test_signing_key.py`.

## 3. Rotar claves de servicio SA-01…SA-03 (Ed25519)

Cada par es privada+pública; un par a medias es un error (`infra/scripts/secretos.sh` lo detecta). Para rotar SA-02:

```bash
podman secret rm jwt_sa02_privada jwt_sa02_publica
CUENTAS_JWT=sa02 infra/scripts/secretos.sh    # genera el par nuevo con umask 077
systemctl --user restart ms-agentes           # C-04 firma con SA-02
```

Repite para SA-03 → reinicia `ms-prediccion`; SA-01 es el par de verificación que C-04/C-06 montan → reinicia
`ms-agentes` y `ms-telemetria`. Como no hay ventana de aceptación de dos claves a la vez [Supuesto], **el reinicio
es la ventana de indisponibilidad**: hacerlo en el orden indicado y verificar con `falsificacion_jwt.sh`.

```bash
pruebas/seguridad/falsificacion_jwt.sh        # 60 casos: firma ajena 401, legítimo OK
pruebas/seguridad/montajes_de_claves.sh       # cada privada en un solo contenedor, mode=0400
```

## 4. Revocar refresh de un usuario (o de todos)

Los refresh se guardan en la lista negra (`token_blacklist`); el acceso ya emitido vale hasta 15 min. Para revocar
**todos** los refresh activos de una PYME en un solo paso, con el rol de migraciones:

```bash
podman run --rm --network datos-nucleo --read-only --cap-drop=ALL \
  --security-opt no-new-privileges --tmpfs /tmp --tmpfs /run/secrets \
  --secret django_secret_key,target=/run/secrets/django_secret_key \
  --secret pg_nucleo_mig,target=/run/secrets/db_password \
  -e DJANGO_SECRET_KEY_FILE=/run/secrets/django_secret_key \
  -e DB_HOST=postgres-nucleo -e DB_NAME=nucleo -e DB_USER=migraciones_nucleo \
  -e DB_PASSWORD_FILE=/run/secrets/db_password \
  localhost/fabpilot-nucleo:dev python manage.py shell -c \
  "from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken; \
   from aplicaciones.cuentas.models import Usuario; \
   ids = Usuario.objects.filter(pyme_id=<ID>).values_list('pk', flat=True); \
   [BlacklistedToken.objects.get_or_create(token=t) for t in OutstandingToken.objects.filter(user_id__in=ids)]"
```

Después, `infra/scripts/limpiar-tokens.sh` ejecuta `manage.py flushexpiredtokens` con el rol de migraciones
(DT-73): `svc_django` no puede borrar y no debe poder. Verificación: el refresh afectado da 401 en `/api/v1/auth/refresh/`.

---

## Simulacro registrado

| Fecha | Escenario | Comando | Resultado |
|---|---|---|---|
| 2026-11-22 | Canal de reporte y guía | `pruebas/seguridad/respuesta_a_incidentes.sh` | todos los escenarios y scripts citados existen |
| 2026-11-22 | Rotación/claves y suplantación | `pruebas/seguridad/falsificacion_jwt.sh` | 60/60 (firma ajena 401, legítimo OK) |
| 2026-11-22 | Secretos y privilegios | `pruebas/seguridad/montajes_de_claves.sh` y `aislamiento_bd.sh` | conformes |

No se rotaron secretos reales de la pila viva durante el simulacro: se verificó que los comandos y scripts citados
existen y que las pruebas que vigilan cada garantía pasan. Una rotación real requiere la ventana acordada.
