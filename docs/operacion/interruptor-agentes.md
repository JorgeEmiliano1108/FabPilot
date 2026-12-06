# Interruptor de emergencia de los agentes (WP-06 / DT-44)

Si se descubre una inyección de instrucciones (LLM01) o un comportamiento inesperado de C-04, se puede apagar el grafo **sin reconstruir ni redesplegar la imagen**.

## Apagar

```bash
podman exec ms-agentes sh -c 'printf false > /run/secrets/agentes_habilitados'
```

`AGENTES_HABILITADOS_FILE` apunta a ese archivo en un `tmpfs`. El valor se lee **en cada petición**, así que no hace falta reiniciar el contenedor. Se aceptan `false`, `0`, `no` y `off` (sin distinción de mayúsculas); cualquier otro valor mantiene los agentes encendidos. Si el archivo no existe, el servicio sigue encendido: el interruptor nunca tira el diagnóstico por un error de lectura.

## Comprobar

```bash
podman exec ms-agentes python -c "import urllib.request,json; print(json.load(urllib.request.urlopen('http://127.0.0.1:8000/v1/salud')))"
# {"estado":"ok","agentes_habilitados":false}
```

## Efecto

- `POST /v1/diagnosticos` y `POST /v1/conversaciones` devuelven **503** con `estado: deshabilitado`; no se lanza trabajo ni se llama a NIM.
- Cada intento deja una línea JSON en el logger `trazas` con `evento=agente_deshabilitado`, `traza_id`, `ruta`, `pyme_id` y `maquina_id`. No lleva tokens ni texto del usuario.
- `GET /v1/salud` sigue respondiendo 200 para que el orquestador no reinicie un servicio sano.

## Encender

```bash
podman exec ms-agentes sh -c 'printf true > /run/secrets/agentes_habilitados'
```

Alternativa de despliegue: `AGENTES_HABILITADOS=false` como variable de entorno. El archivo tiene prioridad; la variable es el respaldo para despliegues sin el montaje `tmpfs` (por ejemplo, una demo local).

## Rollback

Basta con escribir `true`. No hay cambios de esquema ni de imagen que revertir.
