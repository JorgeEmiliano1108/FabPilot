# Proxy inverso (C-02): Nginx

Estado: aceptada (cierra D-04)

**Contexto.** C-02 solo termina TLS, limita peticiones y publica `/api` e `/ingesta` (RNF-01, API4:2023, API9:2023).

**Decisión.** Nginx (imagen oficial `nginx:alpine`, versión 1.31.8 al momento de fijarla), con `limit_req` incluido y una configuración que devuelve 404 a cualquier otra ruta. Corre sin root escuchando en un puerto interno alto, publicado como 443 en el anfitrión (diseño). **Hoy el Quadlet publica 8443**; el puerto definitivo lo decide D-19 (DT-48).

**Consecuencias.** `limit_req` evita un plugin. Escuchar en 443 con Podman rootless exige permitir puertos bajos (`net.ipv4.ip_unprivileged_port_start`) o publicar un puerto alto en desarrollo; P-S09 se verifica sobre el puerto publicado (ver `docs/arquitectura/devops.md`).

**Alternativas descartadas.** Caddy: TLS automático atractivo, pero limitar peticiones requiere un módulo no incluido.

**Enmienda (2026-12-21, DT-122).** Con el reenvío de puertos rootless por defecto (`rootlessport`) el proxy veía a todos los clientes con una sola IP, así que `limit_req`, el bloqueo por cuenta e IP (ADR 0008), la IP de auditoría y el `allow` de `/api/admin/` no distinguían a nadie. Se adopta `rootless_port_forwarder="pasta"` (`infra/podman/50-fabpilot-red.conf`, que enlaza `instalar.sh`). Consecuencias: es experimental en Podman; afecta a todos los contenedores rootless del usuario; rige solo al recrear la red rootless (parar todos los contenedores o reiniciar); el admin sigue accesible solo desde dentro del contenedor (`podman exec`). Se verifica con `pruebas/seguridad/ip_de_origen.sh` sobre la pila viva: un cliente externo llega con su IP real; lo que nace en el propio equipo llega traducido (`127.0.0.1` como la puerta de enlace de la red, y las IP propias como `169.254.1.2`), así que en auditoría esas dos direcciones significan «este equipo». Al activarlo hay que comprobar que la red rootless se recreó: un contador de referencias descuadrado la mantiene viva sin `pasta.sock` y el proxy no arranca (`pesto failed`); con todos los contenedores parados se termina ese `pasta` y se arranca de nuevo. **Alternativa descartada:** activación de sockets de systemd, que exige que Nginx herede el descriptor por un mecanismo no documentado.


**Enmienda (2026-12-26, DT-153).** El proxy local publica 8443 **solo en `127.0.0.1`**: los técnicos entran por Render y la máquina de desarrollo no tiene por qué exponer la pila a su red. `p_s09_puertos.sh` falla si algún Quadlet publica fuera de `127.0.0.1` o si algo del proyecto responde desde la red. Siguen funcionando la app por USB (`adb reverse tcp:8443 tcp:8443`) y `smoke_test.sh`.

**Demo por hotspot (abrir a propósito, sin editar el repositorio):**

```bash
infra/scripts/hotspot.sh                                   # primero: la dirección 10.42.0.1 tiene que existir
mkdir -p ~/.config/containers/systemd/proxy.container.d
printf '[Container]\nPublishPort=10.42.0.1:8443:8443\n' > ~/.config/containers/systemd/proxy.container.d/hotspot.conf
systemctl --user daemon-reload && systemctl --user restart proxy
IP_ESCANEADA=10.42.0.1 PUERTO_PROXY=8443 pruebas/seguridad/p_s09_puertos.sh
FABPILOT_HOST=10.42.0.1 infra/scripts/verificar-host.sh
```

Al terminar, borra `hotspot.conf`, recarga y reinicia el proxy: sin la interfaz del hotspot, el proxy no arrancaría. La APK publicada no confía en la CA local, así que el hotspot necesita una compilación de desarrollo.
