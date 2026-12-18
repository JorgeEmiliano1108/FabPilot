#!/bin/bash
# Ayudantes comunes de los scripts de prueba (DT-77): `ok`, `mal` y el contador `fallos`. Se carga con `source`, no se ejecuta.
#   ok "mensaje"   imprime una línea OK
#   mal "mensaje"  imprime una línea FALLA y suma uno a `fallos`
# El formato de las líneas es el que ya leen los humanos y los scripts que filtran por «OK» y «FALLA».
fallos=0
ok(){ echo "OK     $1"; }
mal(){ echo "FALLA  $1"; fallos=$((fallos + 1)); }
