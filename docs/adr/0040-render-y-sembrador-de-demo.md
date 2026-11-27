# Render como hosting de demo y sembrador fuera del runtime

Estado: aceptada (2026-11-27).

La demo se despliega en Render Free: un Web Service Docker con Django y una Postgres; el endpoint público es el subdominio `onrender.com` y la APK lleva la URL fija. Render gestiona TLS con Let's Encrypt y Google Trust Services. Cadenas observadas: `*.onrender.com` → LE `YR1` → `ISRG Root X1`; `onrender.com` → GTS `WE1` → `GTS Root R4`. La APK fija exactamente esas dos roots y no la CA local ni el almacén del sistema. El plan Free tiene 0.1 CPU / 512 MB, por lo que C-06/C-08/C-09 quedan fuera del contenedor: un sembrador reproducible genera lecturas sintéticas y dispara riesgo, alerta y diagnóstico contra la API desplegada. No se promete push, offline real ni pipeline de planta; el sembrador es evidencia de demostración, no integración industrial.
