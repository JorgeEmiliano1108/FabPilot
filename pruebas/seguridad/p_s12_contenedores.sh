#!/bin/bash
# P-S12 (RNF-05): usuario distinto de 0, raíz de solo lectura, sin capacidades y sin escalamiento.
set -uo pipefail
fallos=0; n=0
for ct in $(podman ps --format '{{.Names}}'); do
  n=$((n+1))
  uid=$(podman exec "$ct" id -u 2>/dev/null)
  ro=$(podman inspect "$ct" --format '{{.HostConfig.ReadonlyRootfs}}')
  caps=$(podman inspect "$ct" --format '{{.HostConfig.CapAdd}}')
  drop=$(podman inspect "$ct" --format '{{len .HostConfig.CapDrop}}')
  nnp=$(podman inspect "$ct" --format '{{.HostConfig.SecurityOpt}}')
  efectivas=$(podman exec "$ct" sh -c 'grep CapEff /proc/self/status | cut -f2' 2>/dev/null)
  ok=1
  [ "$uid" != "0" ] && [ -n "$uid" ] || ok=0
  [ "$ro" = "true" ] || ok=0
  [ "$caps" = "[]" ] || ok=0
  [ "${efectivas:-x}" = "0000000000000000" ] || ok=0
  case "$nnp" in *no-new-privileges*) ;; *) ok=0 ;; esac
  printf '%-22s uid=%-6s ro=%-5s capadd=%s capeff=%s nnp=%s -> %s\n' "$ct" "$uid" "$ro" "$caps" "$efectivas" "$([[ $nnp == *no-new-privileges* ]] && echo si || echo no)" "$([ $ok = 1 ] && echo OK || echo FALLA)"
  [ $ok = 1 ] || fallos=$((fallos+1))
done
[ "$n" -gt 0 ] || { echo "no hay contenedores en ejecución"; exit 2; }
[ "$fallos" -eq 0 ] && echo "P-S12: $n contenedor(es) conformes" || { echo "P-S12: $fallos fallo(s)"; exit 1; }
