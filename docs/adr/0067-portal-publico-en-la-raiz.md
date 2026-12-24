# El portal público vive en la raíz del host de la demo

Estado: aceptada (2026-12-23). El código está listo; falta desplegarlo en Render.

**Contexto.** El proyecto necesita presentar misión, visión, objetivos, quiénes somos, contacto y la descarga del APK en el mismo enlace de la demo. Ya existía una página de instalación en `sitio-pruebas/` (GitHub Pages), con un guion de terceros para el código QR.

**Opciones consideradas.**
- **Servirlo desde Django en `/`.** Elegida: es el único modo de usar el mismo enlace sin otro servicio. La API sigue bajo `/api/`.
- **Sitio estático aparte.** No se duerme, pero tiene otro enlace.

**Decisión.**
1. `aplicaciones/portal`: una plantilla, una hoja de estilos (WhiteNoise) y una vista de solo lectura.
2. Sin sesión, base de datos, guiones ni recursos de terceros; la respuesta lleva su `Content-Security-Policy`.
3. La descarga apunta a una publicación concreta, con su versión, tamaño, fecha y huella en `vistas.py`. Al publicar un APK nuevo se cambian juntos.
4. No publica nombres ni correos; el contacto son los reportes de GitHub.
5. No pasa por el proxy local (C-02), que solo atiende la API: el portal es de la demo pública.

**Consecuencias.**
- En el plan gratuito de Render el servicio se duerme: la primera visita puede tardar cerca de un minuto. Si el servicio cae, cae el portal.
- Los despliegues en Render fallaban por dos causas: la imagen no copiaba `vendor/orjson` y `bitacora.0006` no podía rellenar el tipo,
  porque en Render el usuario que migra es `svc_django`, al que `0003` le quita UPDATE. El CI ahora arranca la imagen con ese mismo usuario.
- `sitio-pruebas/` se mantiene hasta comprobar el portal desplegado; después se redirige o se retira.
- La ruta es pública y está clasificada como tal en la matriz de denegación. No cambia el contrato OpenAPI.
