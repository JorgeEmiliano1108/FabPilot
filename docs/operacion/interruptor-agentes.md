# Interruptor de emergencia de los agentes (WP-06 / DT-44)

Si se descubre una inyección de instrucciones (LLM01) o un comportamiento inesperado de C-04, se puede apagar el grafo **sin reconstruir ni redesplegar la imagen**.

## Apagar

```bash
podman exec ms-agentes sh -c 'printf false > /app/estado/agentes_habilitados'
```

`AGENTES_HABILITADOS_FILE` apunta a ese archivo, en el volumen `ms-agentes-estado`: el valor **sobrevive a reinicios** y se lee en cada petición y en cada vuelta del worker del outbox. Solo `true`, `1`, `yes` u `on` encienden; cualquier otro valor, o un archivo ausente o ilegible, **apaga**. El volumen nuevo nace con `true`.

## Comprobar

```bash
podman exec ms-agentes python -c "import ssl,json,urllib.request; c=ssl.create_default_context(cafile='/run/secrets/ca.crt'); print(json.load(urllib.request.urlopen('https://127.0.0.1:8000/v1/salud',context=c)))"
# {"estado":"ok","agentes_habilitados":false}
```

## Efecto

- `POST /v1/diagnosticos` y `POST /v1/conversaciones` devuelven **503** con `estado: deshabilitado`; no se lanza trabajo ni se llama a NIM.
- Cada intento deja una línea JSON en el logger `trazas` con `evento=agente_deshabilitado`, `traza_id`, `ruta`, `pyme_id` y `maquina_id`. No lleva tokens ni texto del usuario.
- El worker del outbox no reclama filas: los diagnósticos quedan En proceso sin gastar intentos y se atienden al encender.
- `GET /v1/salud` sigue respondiendo 200 para que el orquestador no reinicie un servicio sano.

## Encender

```bash
podman exec ms-agentes sh -c 'printf true > /app/estado/agentes_habilitados'
```

Alternativa de despliegue: `AGENTES_HABILITADOS=false` como variable de entorno. El archivo tiene prioridad; la variable es el respaldo para despliegues sin `AGENTES_HABILITADOS_FILE` (por ejemplo, Render o una demo local).

## Rollback

Basta con escribir `true`. No hay cambios de esquema ni de imagen que revertir.
