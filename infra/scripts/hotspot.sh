#!/bin/bash
# Demo: esta máquina es el host. Levanta hotspot FabPilot en 10.42.0.1.
# Zero trust: móvil entra a esta red; app valida HTTPS con CA fijada + JWT.
set -euo pipefail

ssid=${FABPILOT_SSID:-FabPilot}
password=${FABPILOT_WIFI_PASSWORD:-FabPilot2026}

# Si ya está en modo AP con 10.42.0.1, no tocar.
if ip -4 -o addr show dev wlp57s0 2>/dev/null | grep -q '10.42.0.1'; then
  echo "Hotspot ya activo: $ssid -> 10.42.0.1/24"
  exit 0
fi

nmcli dev wifi hotspot ifname wlp57s0 ssid "$ssid" password "$password" >/dev/null
sleep 4
ip -4 -o addr show dev wlp57s0 | grep -q '10.42.0.1' || {
  echo "FALLO: hotspot no tomó 10.42.0.1" >&2
  exit 1
}
echo "Hotspot activo: SSID=$ssid PASS=$password GATEWAY=10.42.0.1"
