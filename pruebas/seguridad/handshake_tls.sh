#!/bin/bash
# DT-08 (A02:2025): un cliente Python con `ssl.create_default_context` (modo estricto desde 3.13: exige Authority Key Identifier)
# completa el apretón de manos con la hoja de cada servicio emitida por infra/scripts/certificados.sh. Sin Podman ni red:
# genera la PKI en una carpeta temporal y levanta un servidor TLS local por servicio. `tls_interno.sh` solo mira configuración;
# esta prueba es la que habría visto «Missing Authority Key Identifier» en la pila viva.
set -uo pipefail
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
source "$raiz/pruebas/lib/comun.sh"
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
FABPILOT_CERT_DIR="$d" "$raiz/infra/scripts/certificados.sh" >/dev/null || { mal "certificados.sh no generó la PKI"; exit 1; }
salida=$(python3 -I - "$d" <<'PY'
import socket, ssl, sys, threading
d = sys.argv[1]
for servicio in ("django", "ms-agentes", "ms-conocimiento", "ms-ingesta", "ms-prediccion", "ms-telemetria"):
    servidor = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    servidor.load_cert_chain(f"{d}/{servicio}.crt", f"{d}/{servicio}.key")
    with socket.create_server(("127.0.0.1", 0)) as escucha:
        puerto = escucha.getsockname()[1]
        def atender():
            try:
                with servidor.wrap_socket(escucha.accept()[0], server_side=True) as c:
                    c.recv(1)
            except Exception:
                pass
        hilo = threading.Thread(target=atender, daemon=True); hilo.start()
        cliente = ssl.create_default_context(cafile=f"{d}/ca.crt")
        try:
            with cliente.wrap_socket(socket.create_connection(("127.0.0.1", puerto)), server_hostname=servicio) as c:
                c.send(b"x")
            print(f"OK     {servicio}: apretón de manos estricto con la CA local")
        except ssl.SSLError as e:
            print(f"FALLA  {servicio}: {e.reason or e}")
        hilo.join(2)
PY
)
echo "$salida"
n=$(grep -c '^FALLA' <<<"$salida" || true)
[ "$n" -eq 0 ] && echo "handshake TLS: todo en orden" || { echo "handshake TLS: $n fallo(s)"; exit 1; }
