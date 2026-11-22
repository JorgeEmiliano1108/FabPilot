# Política de seguridad de FabPilot

FabPilot es un prototipo de mantenimiento predictivo. Este documento dice cómo reportar un hallazgo y qué se hace
después. La autoridad de requisitos es `docs/MATRIZ_TRAZABILIDAD.md`; los riesgos vivos están en
`docs/seguridad/owasp.md`, el inventario de deuda en `docs/deuda-tecnica.md` y el procedimiento operativo en
`docs/seguridad/respuesta-a-incidentes.md`.

## Versiones soportadas

| Versión | Estado |
|---|---|
| `demo/piloto` (v0.2 en desarrollo) | soportada; es la única rama con despliegue en la pila de desarrollo |
| `main` | **no desplegable** todavía: va 32 commits por detrás (slice G-1, DT-01) |

## Reportar una vulnerabilidad

**Canal:** correo a **seguridad@fabpilot.example** (o, si el proyecto se publica, el canal privado de GitHub de
seguridad). No abras un issue público con detalles explotables.

Incluye: componente y versión/commit, pasos para reproducir, impacto esperado y, si puedes, una prueba que falle.
Recibirás acuse en 3 días hábiles [Supuesto: sin SLA externo]. **No reportes datos reales de ninguna PYME**: la demo
usa solo datos sembrados (`python manage.py sembrar_demo`).

## Alcance y fuera de alcance

- **Dentro:** núcleo Django (C-03), app Flutter (C-01), microservicios (C-04/C-05/C-06), proxy (C-02), Quadlet y secretos.
- **Fuera:** puerta de datos reales (D-30/D-35) — no se abre sin las 8 condiciones de `pruebas/datos_reales/puerta.sh`;
  proveedor LLM externo (D-05) y firma Android con keystore real (F-02, custodia pendiente).

## Controles verificables

No hay controles "declarados" sin prueba. Cada control tiene un P-ID y una evidencia:

| Control | Prueba |
|---|---|
| Aislamiento por PYME (P-S02) | `pruebas/ejecutar_nucleo.sh` → `test_aislamiento_pyme.py` |
| Denegación por rol (P-S10) | `test_matriz_de_denegacion.py` |
| No suplantación entre servicios (A-1) | `pruebas/seguridad/falsificacion_jwt.sh` |
| Privilegios mínimos de BD | `pruebas/seguridad/aislamiento_bd.sh` |
| Secretos y montajes | `pruebas/seguridad/montajes_de_claves.sh`, `claves_de_servicio.sh` |
| Calidad de las pruebas | `pruebas/ejecutar_mutaciones.sh` (mutación versionada) |

La imagen de ejecución no lleva `pip`, corre sin root, con raíz de solo lectura, sin capacidades y con
`no-new-privileges` (`pruebas/seguridad/p_s12_contenedores.sh`).

## Principio

Denegar por defecto, el servidor decide en cada petición (la app solo muestra), y **nunca aplicar a la pila viva sin
respaldo, etiqueta de retroceso y confirmación escrita**. Ante un incidente, sigue
`docs/seguridad/respuesta-a-incidentes.md`.
