# Evidencia de S1 · Ingesta web bajo demanda

Fecha: 2026-12-05. ADR 0050. Issue `.scratch/multiagente-qwen3/issues/27-ingesta-web-bajo-demanda-y-vista-previa.md`.

## Funcionalidad

- R-01 encola una URL permitida desde P-27: `POST /api/v1/ingestas/` responde 202 con `estado=en_cola`.
- El worker `procesar_ingestas` valida la URL de nuevo, llama a C-11 con SA-06 y deja el Manual **pendiente** en C-10.
- La vista previa `GET /api/v1/ingestas/{id}/vista-previa/` devuelve el Markdown con procedencia, hash, páginas y metadatos.
- R-04 no ve el formulario ni la bandeja; otra PYME recibe 404.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| Host fuera de allowlist, esquema HTTP, credenciales, query y puerto no estándar | Rechazo en C-03 y en C-11 |
| `robots.txt` no verificable o con `Disallow` | `robots_denegado`, sin descarga |
| `<script>`, atributos `on*`, `javascript:` e «ignore previous» | No aparecen en el Markdown extraído |
| Token de otra cuenta o con otro alcance | 401/403 en C-11 |
| Error de extracción | Estado `fallida`, `error_codigo`, sin Manual creado |
| Matriz de denegación | Rutas `/api/v1/ingestas/` incluidas |

## Logs y ejecución

- Núcleo: `666 passed`.
- `ms-conocimiento`: `8 passed`.
- `ms-ingesta`: `7 passed`.
- Flutter: `221 passed`, `flutter analyze` sin issues.
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.
- Imagen `localhost/fabpilot-ms-ingesta:dev` construida y fijada por digest en `infra/quadlet/ms-ingesta.container`.
- Smoke del contenedor: `GET /v1/salud` → `{"estado":"ok"}` con `200 OK` en logs.

## Límite

Producción arranca con `INGESTA_HABILITADA=false`, `MANUALES_HOSTS_PERMITIDOS=` y `URLS_PERMITIDAS=`. No hubo tráfico a un fabricante real: las prueban usan fixtures y un descargador falso. Falta la revisión legal HITL antes de habilitar un dominio.
