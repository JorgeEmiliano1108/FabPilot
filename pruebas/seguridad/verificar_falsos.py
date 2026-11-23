#!/usr/bin/env python3
"""DT-30 / TL-2: los falsos de las pruebas de contrato no pueden inventar rutas. Cada ruta que un falso
responde debe existir en el OpenAPI publicado del servicio que imita (docs/contratos/). No ejecuta los servicios:
lee los `conftest.py` con AST, así que no necesita red, secretos ni contenedores."""
import ast
import json
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

RAIZ = Path(__file__).resolve().parents[2]
CONTRATOS = RAIZ / "docs" / "contratos"
FALSOS = {
    "servicios/ms-agentes/tests/contrato/conftest.py": {
        "FalsoC06": "ms-telemetria", "FalsoC05": "ms-prediccion", "FalsoC03": "nucleo",
    },
    "servicios/ms-prediccion/tests/contrato/conftest.py": {
        "FalsoC06": "ms-telemetria", "FalsoC03": "nucleo",
    },
    "servicios/ms-telemetria/tests/contrato/conftest.py": {},
}

def rutas_en_falso(archivo: str, falso: str) -> set[str]:
    """Extrae del propio falso las rutas literales que responde (sin duplicar la lista en este script)."""
    arbol = ast.parse((RAIZ / archivo).read_text())
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ClassDef) and nodo.name == falso:
            doc = ast.get_docstring(nodo) or ""
            return {palabra.rstrip(".,:") for palabra in doc.split() if palabra.startswith("/")}
    return set()


def rutas_del_contrato(servicio: str) -> set[str]:
    if servicio == "nucleo":
        ruta = CONTRATOS / "nucleo.openapi.yaml"
        return set(yaml.safe_load(ruta.read_text())["paths"])
    nombre = servicio if servicio.startswith("ms-") else f"ms-{servicio}"
    datos = json.loads((CONTRATOS / f"{nombre}.openapi.json").read_text())
    return set(datos["paths"])


def clases_en(archivo: str) -> set[str]:
    arbol = ast.parse((RAIZ / archivo).read_text())
    return {n.name for n in ast.walk(arbol) if isinstance(n, ast.ClassDef) and n.name.startswith("Falso")}


def main() -> int:
    fallos = 0
    for archivo, mapa in FALSOS.items():
        presentes = clases_en(archivo)
        for falso, servicio in mapa.items():
            if falso not in presentes:
                print(f"FALLA  {archivo}: falta el falso {falso}")
                fallos += 1
                continue
            contratadas = rutas_del_contrato(servicio)
            declaradas = rutas_en_falso(archivo, falso)
            inventadas = declaradas - contratadas
            if inventadas:
                print(f"FALLA  {falso}: rutas sin contrato de {servicio}: {sorted(inventadas)}")
                fallos += 1
            else:
                print(f"OK     {falso}: {len(declaradas)} ruta(s) coinciden con {servicio}")
    # DT-28: todo doble en tests/unidad declara en su docstring el puerto del contrato que verifica.
    for archivo in sorted(RAIZ.glob("servicios/*/tests/unidad/*.py")):
        arbol = ast.parse(archivo.read_text())
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.ClassDef) and nodo.name[0].isupper():
                doc = ast.get_docstring(nodo) or ""
                if "puerto" not in doc.lower() and "contrato" not in doc.lower():
                    print(f"FALLA  {archivo.name}:{nodo.name} doble sin puerto/contrato trazado")
                    fallos += 1
    # DT-79: el grafo no debe tener nodos definidos como cierres dentro de _construir (R14).
    grafo = RAIZ / "servicios/ms-agentes/src/ms_agentes/adaptadores/salida/grafo_langgraph.py"
    if grafo.exists():
        arbol = ast.parse(grafo.read_text())
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.FunctionDef) and nodo.name == "_construir":
                anidados = [n.name for n in ast.walk(nodo) if isinstance(n, ast.FunctionDef) and n is not nodo]
                if anidados:
                    print(f"FALLA  _construir con nodos anidados: {anidados}")
                    fallos += 1
                else:
                    print("OK     DT-79: nodos del grafo extraídos a clases")
    print("falsos vs contrato: todo en orden" if not fallos else f"falsos vs contrato: {fallos} fallo(s)")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
