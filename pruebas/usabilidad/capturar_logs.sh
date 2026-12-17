#!/bin/bash
# Captura de una sesión de usabilidad: registro de la app en el teléfono y de la pila local.
# Uso: capturar_logs.sh <directorio> <segundos>   (Ctrl-C corta antes; siempre deja los archivos)
# No imprime secretos: solo vuelca lo que cada componente ya registra.
set -uo pipefail
dir=${1:?uso: capturar_logs.sh <directorio> <segundos>}
segundos=${2:-0}
mkdir -p "$dir"
inicio=$(date +%s)
pids=()

limpiar(){
  for p in "${pids[@]}"; do kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  echo "captura terminada: $dir"
}
trap limpiar EXIT INT TERM

{
  echo "fecha: $(date -Is)"
  echo "equipo: $(hostname)"
  adb devices 2>&1
  podman ps --format '{{.Names}} {{.Status}}' 2>&1
} > "$dir/estado.txt" 2>&1

# Teléfono: solo las líneas de Flutter (el Registro de la app escribe por developer.log).
# threadtime: fecha, hora y milisegundos; `utc` no existe en Android 13.
adb logcat -v threadtime -s flutter:I '*:S' > "$dir/app.logcat" 2>&1 &
pids+=($!)

# Pila local: desde el inicio de la captura, con marca de tiempo. Nunca postgres (SQL con datos).
for c in proxy django ms-telemetria ms-prediccion ms-agentes ms-conocimiento ms-ingesta; do
  podman container exists "$c" 2>/dev/null || continue
  podman logs -f --timestamps --since "$inicio" "$c" > "$dir/$c.log" 2>&1 &
  pids+=($!)
done

if [ "$segundos" -gt 0 ]; then sleep "$segundos"; else wait; fi
