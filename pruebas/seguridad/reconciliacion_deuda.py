#!/usr/bin/env python3
"""Reconciliación del registro de deuda (auditoría 2026-11-22). Cada deuda cerrada por el código debe estar
marcada Hecha y su issue del tracker con Status: closed. Ejecutable sin red ni secretos."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DEUDA = RAIZ / "docs" / "deuda-tecnica.md"
ISSUES = Path("/home/paul/FabPilot/.scratch/backend-v0.2/issues")
CALIDAD = RAIZ / "docs" / "calidad" / "iso25012-25040.md"

CERRADAS = {
    "DT-05": "1125688", "DT-16": "066963c 50072f9", "DT-17": "f54ffff 4f1741c",
    "DT-18": "53c5ff5 263046e", "DT-27": "91da3da", "DT-36": "e5ededf", "DT-56": "61bd9b7",
}
ISSUES_CERRADAS = {
    "06-ed25519-en-pila-viva", "07-digests-y-sbom", "08-limites-de-recursos", "09-simulador-y-red-borde",
    "10-tokens-aud-iat-y-signing-key", "11-paginacion-tls-y-secretos", "12-ingesta-y-enmascarado",
    "13-security-md-e-incidentes", "27-tl4-y-dobles-por-contrato", "28-deduplicacion-y-cableado-muerto",
}


def estado_de(id_: str) -> str:
    for linea in DEUDA.read_text().splitlines():
        if linea.startswith(f"| {id_} |"):
            return linea.rstrip("| \t").rsplit("|", 1)[-1].strip()
    return "(sin fila)"


def main() -> int:
    fallos = 0
    # DT-76: una sola prueba de P-U06. El control negativo vive en el shell parametrizado por servicio;
    # los antiguos test_arquitectura.py ×3 duplicaban la misma comprobación.
    duplicados = sorted(str(p.relative_to(RAIZ)) for p in RAIZ.glob("servicios/*/tests/unidad/test_arquitectura.py"))
    if not duplicados:
        print("OK     P-U06 con una sola fuente")
    else:
        print(f"FALLA  P-U06 duplicado en: {', '.join(duplicados)}")
        fallos += len(duplicados)
    # Regla de cierre: desde b2caee0 (B1), toda DT cerrada debe tener fila en calidad §3.
    # Los 23 cierres de la reconciliación e4054f6 (misma fecha, anteriores a B1) quedan amparados por su evidencia.
    GRANDFATHERED = {
        "DT-09", "DT-10", "DT-11", "DT-32", "DT-42", "DT-45", "DT-46", "DT-47", "DT-48", "DT-58", "DT-59",
        "DT-62", "DT-63", "DT-64", "DT-65", "DT-66", "DT-67", "DT-68", "DT-73", "DT-77", "DT-78", "DT-80", "DT-81",
    }
    registradas = {ln.split("|")[1].strip() for ln in CALIDAD.read_text().splitlines() if ln.startswith("| DT-")}
    for linea in DEUDA.read_text().splitlines():
        if not linea.startswith("| DT-"):
            continue
        id_ = linea.split("|")[1].strip()
        estado = estado_de(id_)
        fecha = re.search(r"(\d{4}-\d{2}-\d{2})", estado)
        if "Hecha" in estado and fecha and fecha.group(1) >= "2026-11-22" and id_ not in registradas and id_ not in GRANDFATHERED:
            print(f"FALLA  {id_} cerrada el {fecha.group(1)} sin fila en calidad §3")
            fallos += 1
    # Coherencia documento↔código (auditoría 2026-11-22).
    columnas = [ln for ln in DEUDA.read_text().splitlines() if ln.startswith("| DT-") and len(ln.strip("| \t").split("|")) != 8]
    if columnas:
        print(f"FALLA  {len(columnas)} fila(s) de deuda con columnas incorrectas")
        fallos += len(columnas)
    else:
        print("OK     tabla de deuda con 8 columnas")
    m = re.search(r"hay (\d+) archivos `pantalla_\*\.dart`", DEUDA.read_text())
    pantallas = len(list((RAIZ / "app/lib/funciones").glob("*/presentacion/pantalla_*.dart")))
    if m and int(m.group(1)) != pantallas:
        print(f"FALLA  DT-20 dice {m.group(1)} pantallas, hay {pantallas}")
        fallos += 1
    else:
        print(f"OK     DT-20: {pantallas} pantallas")
    banco = RAIZ / "app/test/ui/banco.dart"
    if not banco.exists() or "meetsGuideline" not in banco.read_text():
        print("FALLA  DT-34 dice 0 pautas de accesibilidad, pero banco.dart las usa")
        fallos += 1
    else:
        print("OK     DT-34: pautas de accesibilidad presentes en app/test")

    # Coherencia del registro (auditoría 2026-11-22): "Cerrada" exige fila en calidad §3;
    # "Bloqueada (aprobación del ADR X)" exige que ese ADR siga en propuesta.
    for linea in DEUDA.read_text().splitlines():
        if not linea.startswith("| DT-"):
            continue
        id_ = linea.split("|")[1].strip()
        estado = estado_de(id_)
        if "Cerrada" in estado and id_ not in registradas:
            print(f"FALLA  {id_} marcada Cerrada sin fila en calidad §3")
            fallos += 1
        m = re.search(r"Bloqueada \(aprobación del ADR (\d{4})\)", estado)
        if m:
            adrs = list((RAIZ / "docs/adr").glob(f"{m.group(1)}-*.md"))
            if not adrs or "Estado: propuesta" not in adrs[0].read_text():
                print(f"FALLA  {id_} bloqueada por aprobación de un ADR ya aceptado ({m.group(1)})")
                fallos += 1

    # Riesgo aceptado: si una DT se cierra así, la decisión debe estar registrada (DT-08/D-35, DT-48/D-19).
    decisiones = (RAIZ / "docs/operacion/decisiones-pendientes.md").read_text()
    decisiones_registradas = set(re.findall(r"^\| \*\*(D-\d+)", decisiones, re.M))
    for linea in DEUDA.read_text().splitlines():
        if not linea.startswith("| DT-"):
            continue
        id_ = linea.split("|")[1].strip()
        estado = estado_de(id_)
        if "riesgo aceptado por escrito" not in estado:
            continue
        for decision in re.findall(r"D-\d+", estado):
            if decision not in decisiones_registradas:
                print(f"FALLA  {id_}: riesgo aceptado sin decisión {decision} registrada")
                fallos += 1

    for id_, commit in CERRADAS.items():
        estado = estado_de(id_)
        if "Hecha" in estado:
            print(f"OK     {id_} marcada Hecha")
        else:
            print(f"FALLA  {id_} sigue '{estado}' aunque está cerrada por {commit}")
            fallos += 1
    for nombre in sorted(ISSUES_CERRADAS):
        archivo = ISSUES / f"{nombre}.md"
        if archivo.exists() and "Status: closed" in archivo.read_text():
            print(f"OK     issue {nombre} cerrado")
        else:
            print(f"FALLA  issue {nombre} sin Status: closed")
            fallos += 1
    print("reconciliación de deuda: todo en orden" if not fallos else f"reconciliación de deuda: {fallos} fallo(s)")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
