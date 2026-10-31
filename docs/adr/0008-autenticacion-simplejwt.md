# Autenticación de usuarios: simplejwt con tiempos configurables

Estado: aceptada (esqueleto; la política completa va en el Sprint 1)

**Contexto.** RF-01: token de acceso de 15 min y de refresco de 8 h, bloqueo de 15 min tras 5 intentos [meta propuesta].

**Decisión.** `djangorestframework-simplejwt` con `ACCESS_TOKEN_LIFETIME` y `REFRESH_TOKEN_LIFETIME` leídos de variables de entorno (15 y 480 min por defecto). El rol viaja en el token solo para que la app muestre u oculte; Django decide en cada petición con la base de datos (MASVS-AUTH). El bloqueo por intentos queda para HU-01.

**Consecuencias.** Un rol cambiado se refleja cuando vence el acceso. La lista de revocación no se implementa en el MVP.

**Alternativas descartadas.** Sesiones de Django con cookies: mal ajuste para una app móvil y para CSRF.
