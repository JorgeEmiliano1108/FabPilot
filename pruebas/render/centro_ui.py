#!/usr/bin/env python3
"""Devuelve el centro de un control de la pantalla actual del dispositivo.

Uso: centro_ui.py --desc "Iniciar sesión" | --edit 1 | --edit 2
Evita coordenadas fijas: la app cambia de layout y el móvil puede estar en horizontal.
"""
import argparse
import subprocess
import xml.etree.ElementTree as ET

DISPOSITIVO = "ZY22FWT7TP"


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--desc", help="content-desc exacto del control")
    g.add_argument("--text", help="texto exacto del control")
    g.add_argument("--desc-contains", help="parte del content-desc del control")
    g.add_argument("--edit", type=int, choices=(1, 2, 3), help="1=primero, 2=segundo, 3=tercer campo de texto")
    args = ap.parse_args()

    subprocess.run(["adb", "-s", DISPOSITIVO, "shell", "uiautomator", "dump", "/sdcard/ui.xml"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    xml = subprocess.run(["adb", "-s", DISPOSITIVO, "exec-out", "cat", "/sdcard/ui.xml"],
                         stdout=subprocess.PIPE, check=True).stdout
    raiz = ET.fromstring(xml)
    if raiz.get("rotation") != "0":
        raise SystemExit("La pantalla no está en retrato: ejecuta user_rotation 0")

    editables = [n for n in raiz.iter("node") if "EditText" in n.get("class", "")]
    nodo = None
    if args.desc is not None:
        nodo = next((n for n in raiz.iter("node") if n.get("content-desc") == args.desc), None)
    elif args.text is not None:
        nodo = next((n for n in raiz.iter("node") if (n.get("text") or "").strip() == args.text), None)
    elif args.desc_contains is not None:
        nodo = next((n for n in raiz.iter("node") if args.desc_contains in (n.get("content-desc") or "")), None)
    else:
        nodo = editables[args.edit - 1] if len(editables) >= args.edit else None
    if nodo is None:
        raise SystemExit(f"No se encontró el control {vars(args)}")

    x1, y1, x2, y2 = map(int, nodo.get("bounds").strip("[]").replace("][", ",").split(","))
    print((x1 + x2) // 2, (y1 + y2) // 2)


if __name__ == "__main__":
    main()
