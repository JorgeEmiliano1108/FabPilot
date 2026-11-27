# Notificaciones en app, sin push

Estado: aceptada (2026-11-27).

El MVP debe mostrar notificaciones al técnico y al administrador. Se implementa campana in-app con endpoint propio (`/api/v1/notificaciones/`) y contador de no leídas; no se usa FCM ni otro push del sistema. Push exigiría credenciales de proveedor, permisos OS y prueba en dispositivo fuera del corte del 30-nov. La campana consultation es polled por la app y el badge sale del servidor, nunca de un placeholder. Riesgo aceptado: sin app abierta no hay aviso; se documenta como notificación in-app, no push.
