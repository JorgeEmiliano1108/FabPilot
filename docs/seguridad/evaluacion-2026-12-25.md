# Evaluación de seguridad previa a 0.1.3 (2026-12-25)

**Qué es:** autoevaluación automatizada guiada por OWASP ASVS 5.0, API Security Top 10:2023, MASVS, Top 10 para LLM y prácticas de SLSA y NIST SSDF. **No** es una certificación, ni un pentest externo, ni una verificación requisito por requisito de ASVS nivel 2.

**Dónde:** commits de la rama `buzon-de-recomendaciones`, en contenedores desechables. El análisis dinámico usó la imagen de Render en una red sin salida. Contra el Render público solo se pidió `/api/v1/salud` y rutas sin credenciales.

## Control, prueba y resultado
| Área | Prueba | Resultado |
|---|---|---|
| Permisos por rol y entre empresas (API1, API5) | Suite del núcleo: matriz de denegación y aislamiento | 961 en verde |
| Sesiones y autenticación (ASVS, API2) | Suite del núcleo, `falsificacion_jwt` incluido en los servicios | En verde |
| Entradas (API8, ASVS) | Schemathesis 4.36.5 sobre `nucleo.openapi.yaml`, como Técnico y como Administrador | 500 encontrados y corregidos; en la repetición del Técnico solo quedan 503 de servicios no levantados |
| Análisis dinámico | ZAP `zap-api-scan`, 193 URL, con token de Técnico | 0 fallos; 2 avisos esperados (503 y respuestas no JSON) |
| Cabeceras | Imagen de Render con `X-Forwarded-Proto: https` | HSTS, `nosniff`, `X-Frame-Options`, `Referrer-Policy` |
| Código | Semgrep (`ERROR`), ruff, mypy | Sin hallazgos |
| Secretos | gitleaks sobre el historial | 1 falso positivo corregido; después, sin fugas |
| Dependencias | `pip-audit`, auditoría de Dart | Sin vulnerabilidades conocidas (altas o críticas con corrección en Dart) |
| Imágenes | Trivy sobre las imágenes `:dev` locales, construidas antes de este cambio | En verde |
| Contenedores y red | `ci-local.sh --seguridad`: roles, proxy, TLS, secretos, límites, SBOM | En verde |
| App (MASVS) | Revisión estática del manifiesto, red, almacén y registros | Ver abiertos |
| IA (LLM01, LLM05) | Pruebas de inyección fuera de línea; saneado de la salida | En verde; sin proveedor real |

No se corrieron las etapas `imagenes` y `contratos` (reetiquetan las imágenes de la pila local). El contrato del núcleo lo cubren sus pruebas.

## Corregido
- **Media:** repetir un alta (máquina, componente, repuesto o ficha) respondía 500; ahora 409 con explicación (`5f508e1`).
- **Baja:** un `offset` fuera del rango de la base rompía el listado de paros y el de logs.
- **Baja:** un literal de prueba habría hecho fallar gitleaks en CI (`7b38cbd`).

## Abierto
| Severidad | Hallazgo |
|---|---|
| Alta (operativa, del responsable) | `DEMO_CLAVE` publicada sigue sin rotar (DT-136); clave NIM por rotar (DT-83) |
| Media | La app instalada hoy en el teléfono es de depuración: depurable y confía en CA de usuario. Se sustituye con el APK firmado |
| Media | Cifrado local sin comprobar en dispositivo (DT-13) |
| Media | Inyección de instrucciones sin probar con el modelo real (DT-70) |
| Baja | La app abre la URL de pago que da el servidor sin comprobar esquema ni dominio |
| Baja | Sin `FLAG_SECURE` ni ofuscación del APK |
| Baja | Sin atestación de procedencia ni firma de artefactos (SLSA) |
| Baja | Salida del modelo: riesgo residual aceptado (DT-61, ADR 0063) |

Condición del plan (sin críticos ni altos abiertos): **no se cumple** hasta rotar las dos claves. No son defectos de código.
