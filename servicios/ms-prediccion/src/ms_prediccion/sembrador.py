"""Sembrador de DEMOSTRACIÓN (nunca producción): 24 lecturas sintéticas, un lote y sus ids.

No usa hardware ni C-06: inyecta las lecturas en el proveedor en memoria y llama a los
mismos clientes HTTP de siempre para crear la alerta en C-03 y pedir el diagnóstico a C-04.
Los tokens se leen de variables de entorno o de sus archivos (JWT_SA_0X_PRIVADA_FILE);
nunca se imprimen. Solo se imprime un registro de estado local para no repetir la alerta
de una máquina en la misma ventana de 6 h.
"""
import argparse
import json
import os
import random
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .adaptadores.salida import memoria
from .adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteDiagnosticosC04
from .adaptadores.salida.modelo_red import ModeloRedNeuronal
from .adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from .dominio.casos_de_uso import EvaluarLote, EvaluarMaquina, inicio_de_ventana
from .dominio.modelos import LecturaResumen, MaquinaAEvaluar

# Medias y desviaciones del model card; valores de falla del simulador C-09. Solo simulación.
BASE = {"vibracion_mm_s": (2.5, 0.3), "temperatura_c": (45.0, 2.0)}
FALLA = {"vibracion_mm_s": 8.0, "temperatura_c": 70.0}
MUESTRAS, INTERVALO = 24, timedelta(minutes=15)  # 6 h de lookback
ESTADO_POR_DEFECTO = Path(tempfile.gettempdir()) / "fabpilot-sembrador-estado.json"


def generar(semilla: int, ahora: datetime):
    """Rampa determinista: mitad en operación normal, mitad subiendo hasta FALLA."""
    azar = random.Random(semilla)
    inicio = ahora - INTERVALO * (MUESTRAS - 1)
    degradar_desde = MUESTRAS // 2
    for i in range(MUESTRAS):
        avance = 0.0 if i < degradar_desde else (i - degradar_desde + 1) / (MUESTRAS - degradar_desde)
        valores = {nombre: round(azar.gauss(media, desv) + avance * (FALLA[nombre] - media), 3)
                   for nombre, (media, desv) in BASE.items()}
        yield LecturaResumen(id=f"L-{semilla}-{i:03d}", marca_de_tiempo=inicio + i * INTERVALO, valores=valores)


def _clave_de_ventana(pyme_id: int, maquina_id: int, inicio: datetime) -> str:
    return f"{pyme_id}:{maquina_id}:{inicio.isoformat()}"


def _leer_estado(ruta: Path) -> dict:
    try:
        datos = json.loads(ruta.read_text())
    except (OSError, ValueError):
        return {}
    return datos if isinstance(datos, dict) else {}


def _imprimir(registro: dict) -> None:
    """Solo ids y valores numéricos: ningún token, cabecera ni ruta de secreto."""
    print(f"dispositivo={registro['dispositivo']} pyme_id={registro['pyme_id']} maquina_id={registro['maquina_id']}")
    print(f"ventana={registro['ventana']} lecturas={registro['lecturas']} lectura_id={registro['lectura_id']}")
    print(f"riesgo_id={registro['riesgo_id']} puntaje={registro['puntaje']} umbral={registro['umbral']} "
          f"nivel={registro['nivel']} sin_evidencia={registro['sin_evidencia']}")
    print(f"alerta_id={registro['alerta_id'] if registro['alerta_id'] is not None else '(sin alerta)'}")
    print(f"diagnostico_id={registro['diagnostico_id'] if registro['diagnostico_id'] is not None else '(sin diagnostico)'}")


def _incompleto(registro: dict) -> bool:
    """Falta la Alerta o el Diagnóstico: la demo no está lista y la verificación debe fallar."""
    return registro["alerta_id"] is None or registro["diagnostico_id"] is None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ms_prediccion.sembrador")
    p.add_argument("--pyme-id", type=int, default=int(os.environ.get("PYME_ID", "1")))
    p.add_argument("--maquina-id", type=int, default=int(os.environ.get("MAQUINA_ID", "7")))
    p.add_argument("--umbral", type=float, default=float(os.environ.get("UMBRAL", "0.7")))
    p.add_argument("--dispositivo", default=os.environ.get("DISPOSITIVO", "sim-01"))
    p.add_argument("--semilla", type=int, default=int(os.environ.get("SEMILLA", "42")))
    p.add_argument("--url-nucleo", default=os.environ.get("URL_NUCLEO", "http://localhost:8000"))
    p.add_argument("--url-agentes", default=os.environ.get("URL_AGENTES", "http://localhost:8001"))
    p.add_argument("--estado", type=Path, default=Path(os.environ.get("SEMBRADOR_ESTADO", ESTADO_POR_DEFECTO)))
    p.add_argument("--permitir-incompleto", action="store_true",
                   default=os.environ.get("SEMBRADOR_PERMISIVO") == "1",
                   help="Termina 0 aunque no haya Alerta o Diagnóstico (solo desarrollo).")
    a = p.parse_args(argv)

    ahora = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    inicio = inicio_de_ventana(ahora)
    clave = _clave_de_ventana(a.pyme_id, a.maquina_id, inicio)
    estado = _leer_estado(a.estado)
    if clave in estado:  # idempotente: ya hubo alerta para esta máquina en esta ventana
        registro = estado[clave]
        _imprimir(registro)
        if not a.permitir_incompleto and _incompleto(registro):
            print("FALLO: la siembra anterior no produjo Alerta y Diagnóstico completos", file=sys.stderr)
            return 1
        return 0

    lecturas = list(generar(a.semilla, ahora))
    proveedor = memoria.ProveedorDeLecturasMemoria()
    for lectura in lecturas:
        proveedor.sembrar(a.pyme_id, a.maquina_id, lectura)

    alertas = ClienteAlertasNucleo(a.url_nucleo)
    diagnosticos = ClienteDiagnosticosC04(a.url_agentes)
    lote = EvaluarLote(
        EvaluarMaquina(proveedor, ModeloRedNeuronal(), alertas, AlmacenEnMemoria(), ahora=lambda: ahora),
        diagnosticos, ahora=lambda: ahora,
    )
    [resultado] = lote.evaluar([MaquinaAEvaluar(pyme_id=a.pyme_id, maquina_id=a.maquina_id, umbral=a.umbral)], ahora=ahora)

    registro = {
        "dispositivo": a.dispositivo, "pyme_id": a.pyme_id, "maquina_id": a.maquina_id,
        "ventana": inicio.isoformat(), "lecturas": len(lecturas), "lectura_id": lecturas[0].id,
        "riesgo_id": resultado.id, "puntaje": resultado.puntaje, "umbral": resultado.umbral,
        "nivel": resultado.nivel, "sin_evidencia": resultado.sin_evidencia,
        "alerta_id": resultado.alerta_creada_id, "diagnostico_id": resultado.diagnostico_id,
    }
    if resultado.alerta_creada_id is not None:
        estado[clave] = registro
        a.estado.parent.mkdir(parents=True, exist_ok=True)
        a.estado.write_text(json.dumps(estado, ensure_ascii=False, indent=2, sort_keys=True))
    _imprimir(registro)
    if not a.permitir_incompleto and _incompleto(registro):
        print("FALLO: faltan la Alerta o el Diagnóstico; la demo no está lista", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
