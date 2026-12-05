# Auditoría dentro de la app en dispositivo real

Fecha: 2026-12-05. Dispositivo: Motorola moto g52, `ZY22FWT7TP`, Android 13, 1080 × 2400, ADB conectado. Comando:

```bash
cd app
flutter test integration_test/app_auditoria_test.dart --device-id ZY22FWT7TP --no-uninstall
```

Ejecutado dos veces: con `font_scale=1.0` y con `font_scale=2.0`. Ambas terminaron **9/9 en verde**. Escala restaurada a 1.0 al final.

## Qué se demostró dentro de la app

| Propiedad | Prueba | Observación observable |
|---|---|---|
| Usabilidad básica | AUD-02 | Barra inferior con 5 destinos para R-01; Borradores accesible; nombre de Máquina, no ID |
| Amigabilidad / intuitiva | AUD-01, AUD-04 | Texto del glosario: «Asistente de IA», «causa probable», «en proceso»; sin jerga de agente |
| Navegación desde contexto | AUD-11, AUD-12, AUD-13 | Bandeja de fuentes, Plan de mantenimiento y chat se abren desde la pantalla correcta |
| Accesible | AUD-01, AUD-04 + escala 200 % | Sin desbordamientos a 200 %; ID de evidencia sigue disponible tras tocar la fila; acciones táctiles visibles |
| Segura | AUD-01, AUD-13, AUD-15 | Sin número de serie, correos ni tokens en pantalla; sin acciones de aprobar/pagar en el chat; sin campos de tarjeta |
| Mínimo privilegio | AUD-03 | R-04 ve la Ficha en solo lectura y no ve Aprobar, Componentes ni Borradores |
| Integración | AUD-14, AUD-15 | Feedback y pago se confirman con resumen visible y dejan constancia en el repositorio falso de la prueba |
| No engaño | AUD-01, AUD-12 | «Sin evidencia suficiente» es un resultado válido; el Plan dice «Sin fecha de compra» / «Sin contador de horas» en vez de inventar fechas |

## Hallazgos corregidos durante la ejecución a 200 %

1. La fila de evidencia quedaba fuera de pantalla: la prueba ahora hace `ensureVisible` antes de tocar.
2. El diálogo de tareas desbordaba 309 px: su lista tiene altura acotada y desplazamiento propio.
3. El diálogo de confirmación desbordaba 17 px: el contenido es desplazable.
4. El botón «Sí» del feedback quedaba fuera de pantalla: se hace visible antes de tocar.
5. `PantallaComponentes` desbordaba con tres tarjetas: pasó a una `SingleChildScrollView` con la lista interna sin scroll propio.

Tras estos ajustes, **AUD-01…04 y AUD-11…15 pasan también con texto al 200 %**.

## Evidencia

- `integracion.log`: resultado 9/9 a escala 100 %.
- `/tmp/opencode/auditoria/20261205-161917/integracion.log`: ejecución original.
- `/tmp/opencode/auditoria_font200_v3.log`: ejecución a escala 200 %, 9/9.
- `16_pantalla_final_escala100.png`: captura desde el dispositivo.
- `logcat_final.txt` y `logcat_final_filtrado.txt`: sin `E/flutter`, `Bearer`, tokens, correos ni `SER-SECRETO`.

## Alcance

Todas las prueban ocurren **dentro de la app**, con un repositorio falso determinista: no se enviaron datos a Render ni a Stripe. La integración HTTP real se cubre con las suites de núcleo y servicios; el pago sandbox real sigue pendiente de credenciales HITL.
