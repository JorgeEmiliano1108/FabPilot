# Rotación de la clave de NIM (WP-07 / DT-83)

La clave apareció en el chat durante la verificación del 29-nov. El confinamiento técnico ya está resuelto: Render la entrega por un pipe en memoria y Podman la monta como secreto. **La rotación es HITL de Seguridad**: necesita dueño, ventana y acceso al proveedor. Este runbook deja el procedimiento ejecutable y verificable; no ejecuta la rotación por sí solo.

## Responsable y ventana

- Dueño: Seguridad (el que ejecuta la rotación en el proveedor).
- Ventana: acordar con Operaciones; el reinicio de C-04 interrumpe diagnósticos en curso.
- Antes de empezar: avisar a Operaciones y dejar el interruptor de agentes listo (`docs/operacion/interruptor-agentes.md`). Si algo falla, apagar el grafo en vez de degradar la evidencia.

## Podman (pila local/producción)

La clave **nunca** se pasa por argumentos, variables de entorno ni archivos del repositorio. Solo por stdin.

```bash
# 1) Generar la nueva clave en el proveedor (NVIDIA NIM) y copiarla al portapapeles del operador.
# 2) Rotar el secreto y reiniciar C-04. El script exige confirmación explícita.
printf '%s' 'VALOR_NUEVO' | infra/scripts/rotar-nim.sh --si

# 3) Verificar que el contenedor no expone la clave como variable.
pruebas/seguridad/p_s13_secretos_nim.sh

# 4) Verificar que el grafo sigue funcionando con la clave nueva (mismo secreto, montaje sin cambios).
podman exec ms-agentes python -c "import json,urllib.request; print(json.load(urllib.request.urlopen('http://127.0.0.1:8000/v1/salud')))"
```

`rotar-nim.sh` usa `podman secret create --replace`, así que el nombre `nim_api_key` no cambia y los Quadlet siguen montando el mismo target. Después de rotar, el valor viejo debe revocarse en el panel de NVIDIA.

## Render (demo)

Render no ofrece secretos montados como archivo: `infra/render/entrypoint.sh` entrega la clave a C-04 por `NIM_API_KEY_FILE=/dev/stdin` y borra `NIM_API_KEY` antes del `fork` (ADR 0028, enmienda WP-07). No se materializa en `/tmp`.

1. Generar la nueva clave en NVIDIA.
2. Actualizar el valor de `NIM_API_KEY` en el dashboard de Render.
3. Reiniciar el servicio para que el entrypoint entregue el nuevo valor por el pipe.
4. Comprobar que no queda la clave antigua en los logs de Render ni en el chat.
5. Revocar la clave antigua en NVIDIA.

## Verificación posterior

- `pruebas/seguridad/p_s13_secretos_nim.sh` en verde.
- `pruebas/seguridad/rotacion_nim.sh` en verde (comprueba que el script solo acepta la clave por stdin).
- Evaluación con NIM real: `docs/seguridad/evaluacion-nim-2026-12.md` (opt-in, con la clave rotada).
- Sin rastros de `nvapi-…` en logs, chat, capturas ni respaldos.

## Rollback

Hasta que la evaluación posterior pase, mantener la clave anterior activa en el proveedor. Si el reinicio falla, restaurar el secreto anterior con `printf '%s' 'VALOR_ANTERIOR' | infra/scripts/rotar-nim.sh --si` y reapagar los agentes si hiciera falta. No hay cambios de esquema ni de imagen que revertir.
