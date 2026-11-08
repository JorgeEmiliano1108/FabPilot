# Proxy inverso (C-02): Nginx

Estado: aceptada (cierra D-04)

**Contexto.** C-02 solo termina TLS, limita peticiones y publica `/api` e `/ingesta` (RNF-01, API4:2023, API9:2023).

**Decisión.** Nginx (imagen oficial `nginx:alpine`, versión 1.31.8 al momento de fijarla), con `limit_req` incluido y una configuración que devuelve 404 a cualquier otra ruta. Corre sin root escuchando en un puerto interno alto, publicado como 443 en el anfitrión (diseño). **Hoy el Quadlet publica 8443**; el puerto definitivo lo decide D-19 (DT-48).

**Consecuencias.** `limit_req` evita un plugin. Escuchar en 443 con Podman rootless exige permitir puertos bajos (`net.ipv4.ip_unprivileged_port_start`) o publicar un puerto alto en desarrollo; P-S09 se verifica sobre el puerto publicado (ver `docs/arquitectura/devops.md`).

**Alternativas descartadas.** Caddy: TLS automático atractivo, pero limitar peticiones requiere un módulo no incluido.
