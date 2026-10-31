# Orquestación local: Quadlet de Podman

Estado: aceptada

**Contexto.** RNF-05 y RNF-09 exigen contenedores sin root, raíz de solo lectura, sin capacidades y secretos de Podman. `podman-compose` no está instalado y es un proveedor externo; Podman 5.8 incluye Quadlet.

**Decisión.** Archivos Quadlet (`.network`, `.container`) en `infra/quadlet/`, enlazados a `~/.config/containers/systemd/` por `infra/scripts/instalar.sh`; los secretos se crean con `podman secret create` por `infra/scripts/secretos.sh`. Cada `.container` declara `User=`, `ReadOnly=true`, `DropCapability=ALL`, `NoNewPrivileges=true` y su red.

**Consecuencias.** El arranque depende de systemd de usuario. Los límites de cada contenedor quedan declarados en código revisable y P-S12 los comprueba con `podman inspect`. Hay que enlazar archivos fuera del repositorio (lo confirmó el responsable).

**Alternativas descartadas.** `podman kube play`: no expresa las cinco redes de la Matriz §6.4. `podman-compose`: dependencia extra y soporte parcial de secretos y redes.
