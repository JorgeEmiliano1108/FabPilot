#!/usr/bin/env python3
"""Decide si un informe JSON de Trivy deja pasar una imagen (DT-119). Falla si hay vulnerabilidades o secretos, y también si Trivy no
analizó ningún paquete: un informe vacío no es un informe limpio. La severidad y «solo con corrección» ya vienen filtradas por Trivy.
Uso: evaluar_trivy.py <nombre> <informe.json>"""
import json
import sys


def evaluar(informe: dict) -> tuple[int, list[str]]:
    """Devuelve el número de paquetes analizados y una línea por hallazgo."""
    paquetes, hallazgos = 0, []
    for objetivo in informe.get("Results") or []:
        paquetes += len(objetivo.get("Packages") or [])
        for v in objetivo.get("Vulnerabilities") or []:
            hallazgos.append(f"{v['Severity']} {v['VulnerabilityID']} {v['PkgName']} {v.get('InstalledVersion', '?')} "
                             f"-> {v.get('FixedVersion', '?')}")
        for s in objetivo.get("Secrets") or []:
            hallazgos.append(f"{s['Severity']} secreto {s['RuleID']} en {objetivo.get('Target', '?')}")
    return paquetes, hallazgos


def principal(nombre: str, ruta: str) -> int:
    try:
        with open(ruta, encoding="utf-8") as archivo:
            paquetes, hallazgos = evaluar(json.load(archivo))
    except (OSError, ValueError) as error:
        print(f"FALLA  {nombre}: no se pudo leer el informe ({error})")
        return 1
    if paquetes == 0:
        print(f"FALLA  {nombre}: Trivy no analizó ningún paquete")
        return 1
    for linea in hallazgos:
        print(f"       {linea}")
    estado = f"FALLA  {nombre}: {len(hallazgos)} hallazgo(s)" if hallazgos else f"OK     {nombre}: sin hallazgos"
    print(f"{estado}, {paquetes} paquetes analizados")
    return 1 if hallazgos else 0


if __name__ == "__main__":
    sys.exit(principal(*sys.argv[1:3]))
