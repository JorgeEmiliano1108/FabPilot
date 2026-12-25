# QA en teléfono (2026-12-25)

**Equipo:** moto g52, Android 13, 1080×2400 (387 dp de ancho). **App:** rama `buzon-de-recomendaciones`, instalada con el sufijo temporal `.qa`, contra un núcleo desechable con datos sintéticos, sin los demás servicios. **Quién la recorrió:** un guion por ADB, no personas.

## Incidente: se borró la app instalada en el teléfono
`flutter drive` desinstaló `mx.fabpilot.mantenimiento_predictivo` (0.1.2, instalada el 2026-12-23) a las 16:54:24, al terminar la primera medición de fotogramas. El sufijo `.qa` no lo evitó. Con `allowBackup="false"` sus datos locales no se recuperan. **Regla:** no correr `flutter drive` sin `--keep-app-running` en un teléfono con una instalación que se quiera conservar.

## Resultado
| Prueba | Resultado |
|---|---|
| `integration_test/app_auditoria_test.dart` | 9/9 |
| Acceso vacío, clave errónea y correcta | Mensajes claros |
| Registrar y cerrar un paro, con red y sin ella | Bien; al volver la red se envió una vez, sin duplicados |
| Aprobar y rechazar borrador, notificaciones, menú lateral | Bien |
| Buzón, nota técnica e informe | Guardados; el Administrador ve el mensaje del Buzón |
| Cuentas (DT-135): desactivar, reactivar, restablecer | Bien; desactivar corta la sesión abierta, y tras restablecer la clave anterior falla y la nueva entra |
| Letra al 200 % | El listado de usuarios partía el correo (corregido en `8c2178c`, comprobado en el teléfono) |
| `logcat_limpio.sh` | Sin excepciones ni secretos |
| Arranque y fotogramas | Ver `evidencia/rendimiento-app-2026-12-24.md` |

## Hallazgos abiertos
1. **Media:** los fotogramas al desplazar Paros y Hoy no alcanzan el umbral.
2. **Media:** el informe técnico muestra Markdown sin formato, y el informe y Eventos muestran fechas ISO en UTC.
3. **Baja:** «Acerca de» dice 0.1.0 (texto fijo en `app_es.arb`) y la app es 0.1.2.
4. **Baja:** el icono y la pantalla de arranque son los de Flutter.
5. **Baja:** con el servicio de manuales caído, `GET /api/v1/manuales/` se reintentó 7 veces en 13 s.
6. **Baja:** al 200 %, el contador de notificaciones tapa la campana y roza el borde.

## Después de la QA
Los hallazgos 2, 3, 5 y 6 se corrigieron el mismo día con pruebas en `app/test/funciones/observaciones_de_qa_test.dart`; falta verlos en el teléfono. El icono (4) tiene propuesta sin aplicar.

## Sin probar
TalkBack, orden del foco, tableta, tema claro, completar un alta, `trafico_real_test.dart`, las pantallas que dependen de los microservicios y el despliegue en Render.
