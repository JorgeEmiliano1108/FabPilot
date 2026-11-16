"""Fuente única del código de seguridad de los servicios (S2, ADR 0006 v2).

`infra/scripts/generar-seguridad.py` copia estos módulos en cada servicio con la cabecera «GENERADO». Los servicios no importan este
paquete en ejecución: cada imagen es independiente (decisión D-g del ADR 0006). Este paquete existe para probar el código una vez.
"""
