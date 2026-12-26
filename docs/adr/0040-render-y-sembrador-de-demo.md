# Render como hosting de demo y sembrador fuera del runtime

Estado: aceptada (2026-11-27).

La demo se despliega en Render Free: un Web Service Docker con Django y una Postgres; el endpoint público es el subdominio `onrender.com` y la APK lleva la URL fija. Render gestiona TLS con Let's Encrypt y Google Trust Services. Cadenas observadas: `*.onrender.com` → LE `YR1` → `ISRG Root X1`; `onrender.com` → GTS `WE1` → `GTS Root R4`. La APK fija exactamente esas dos roots y no la CA local ni el almacén del sistema. El plan Free tiene 0.1 CPU / 512 MB, por lo que C-06/C-08/C-09 quedan fuera del contenedor: un sembrador reproducible genera lecturas sintéticas y dispara riesgo, alerta y diagnóstico contra la API desplegada. No se promete push, offline real ni pipeline de planta; el sembrador es evidencia de demostración, no integración industrial.

## Enmienda del 29-nov-2026: dataset curado y fin del crecimiento por reinicio

El sembrador de C-05 **ya no corre en Render**. Guardaba su idempotencia en `/tmp` del contenedor y C-05 dedupe en memoria, así que cada reinicio creaba una Alerta nueva (se acumularon 14 Alertas y 14 Notificaciones, 13 sin Diagnóstico). La evidencia de riesgo → alerta → diagnóstico sigue disponible en la suite local (`test_sembrador_cli.py`, `test_evaluar_lote.py`) y en la fila sembrada por C-03, con `traza_id`, Diagnóstico `completo` y Evidencia citada.

El arranque ejecuta `manage.py limpiar_demo --si-crecio`: si hay más de una Alerta o más de dos Notificaciones, borra solo las filas que crecen de la PYME demo y vuelve a sembrar; si no, solo vuelve a sembrar. La bitácora es de solo inserción (trigger en base) y no se borra; se añade una entrada «Demo restablecida (simulación)». La decisión depende de conteos reales, no de variables del dashboard de Render, porque el servicio no sincroniza `render.yaml`. Usuarios y máquinas se conservan.

## Enmienda del 26-dic-2026: arranque y memoria en el plan gratuito

Con 0,1 CPU y 512 MB el arranque tardaba 130 s y la memoria llegaba a 507 MiB. Se decide: (1) preparar la base en un solo comando (`preparar_arranque`); (2) arrancar los servicios internos cuando el núcleo ya atiende; (3) no arrancar C-05 en Render, salvo `PREDICCION_EN_RENDER=true`. La pila local no cambia.
