# La interfaz se rediseña alrededor del turno: «¿qué hago ahora?»

Estado: aceptada (2026-12-23). Cambia el punto 3 del ADR 0065 (barra de cinco destinos y arranque en Paros). Se entrega por etapas; `DESIGN.md` §14 dice cuáles ya están.

**Contexto.** Todas las tarjetas pesaban igual, la pantalla inicial (Paros) no decía qué atender primero y en tableta se estiraba la vista de teléfono. Se dibujaron tres propuestas sobre Hoy, Paros, Alerta y Máquina y se eligió una.

**Opciones consideradas.**
- **A · Turno.** Una prioridad destacada, el resto en lista y «Registrar paro» a la mano. Elegida: es la que exige menos lectura a quien trabaja con prisa y guantes. Pierde la vista de toda la planta.
- **B · Planta.** Cuadrícula de máquinas como pantalla inicial. Se toma solo su cuadrícula, para la sección Máquinas; como inicio no escala bien con muchas máquinas y la prioridad se lee menos.
- **C · Bitácora viva.** Todo como línea de tiempo. Descartada: lo urgente compite con lo pasado y es la más cara de construir.

**Decisión.**
1. El Técnico **arranca en Hoy**. Registrar un paro sigue a un toque desde Hoy y Paros, con o sin conexión (RF-13).
2. La barra tiene **cuatro destinos**: Hoy · Máquinas · Paros · Borradores. **Bitácora** pasa al cajón, así las etiquetas pueden crecer con la letra del sistema (DT-134).
3. «Lo primero» es el primer elemento que entrega el servidor; la app no reordena la cola.
4. «Registrar paro» es una **pantalla con ruta propia**.
5. Máquinas muestra una **cuadrícula por riesgo** con forma, color y texto.
6. Se conserva el azul `#1F5FA8` y **no se usa el color dinámico** de Android: podría confundirse con los colores de riesgo.
7. El botón atrás del sistema, desde un destino principal distinto de Hoy, vuelve a Hoy; desde Hoy sale **sin pedir confirmación**, para no anular el retroceso predictivo de Android.
8. No se ofrece «Deshacer» un paro guardado: el servidor no borra paros. Un paro equivocado se cierra y se corrige, y ambas acciones quedan en la Bitácora.

**Consecuencias.** No cambian los permisos. El único cambio de servidor es que el borrador publica `alerta`, la Alerta que lo originó, para decidir viendo la causa y la evidencia (aprobado el 23-dic); el contrato del núcleo se regeneró. Sin conexión, Hoy muestra la última cola leída en la sesión y lo dice; la copia vive en memoria, así que al abrir la app sin red solo puede avisar y ofrecer registrar. Como la app ya no arranca en Paros, el envío de la cola del teléfono al reconectar dejó de depender de esa pantalla. Cambian las imágenes de referencia de las pruebas. Las APK ya instaladas conservan la interfaz anterior hasta reconstruirlas.
