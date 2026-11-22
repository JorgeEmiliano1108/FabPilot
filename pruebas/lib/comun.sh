#!/bin/bash
# Ayudantes compartidos de los scripts de prueba (DT-77). Una sola fuente: aquí se decide el formato de OK/FALLA
# y cómo se cuenta y se informa el resultado. Los scripts conservan su lógica; solo traen esta interfaz pequeña.
# Uso: source "$raiz/pruebas/lib/comun.sh"   (tras definir `raiz`)
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
fin(){ if [ "$fallos" -eq 0 ]; then echo "$1: todo en orden"; else echo "$1: $fallos fallo(s)"; exit 1; fi; }
