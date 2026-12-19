"""Plantilla determinista del informe técnico (RF-22). Markdown, sin PDF en Flutter.

El contenido sale solo de datos de la PYME y `numero_serie` se enmascara: el informe
se descarga y se comparte fuera de la app, así que no puede exponer el identificador
completo (RNF-06, M-6).
"""
from typing import Any
import re
from datetime import datetime, timezone


CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_ENLACE = re.compile(r"\[[^\]]*\]\([^)]*\)")
_ETIQUETA = re.compile(r"<[^>]*>")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def _sin_correos(texto: str) -> str:
    """El informe se descarga y se comparte fuera de la app: ningún correo sale en él."""
    return CORREO.sub("[correo omitido]", texto)


def _plano(texto: str | None) -> str:
    """Defensa en profundidad (LLM05): el texto libre se publica como texto plano.

    El Asistente de IA ya sanea su salida en C-04; aquí se repite la regla para los
    datos que puedan venir de otra fuente (bitácora, paros, datos sembrados).
    """
    limpio = _ENLACE.sub("", texto or "")
    limpio = _ETIQUETA.sub("", limpio)
    limpio = _CONTROL.sub(" ", limpio)
    return _sin_correos(" ".join(limpio.split()))


def enmascarar_serie(numero_serie: str | None) -> str:
    if not numero_serie:
        return "—"
    if len(numero_serie) <= 4:
        return "*" * len(numero_serie)
    return f"{'*' * (len(numero_serie) - 4)}{numero_serie[-4:]}"


def generar(*, pyme: Any, maquina: Any, alertas: Any, diagnosticos: Any, paros: Any, entradas: Any) -> str:
    lineas = [
        f"# Informe técnico — {maquina.nombre}",
        "",
        f"- PYME: {pyme.nombre}",
        f"- Marca / modelo: {maquina.marca or '—'} / {maquina.modelo or '—'}",
        f"- Número de serie: {enmascarar_serie(maquina.numero_serie)}",
        f"- Generado: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "",
        "## Alertas y diagnósticos",
        "",
    ]
    if not alertas:
        lineas.append("Sin alertas registradas para esta máquina.")
    for alerta in alertas:
        diag = next((d for d in diagnosticos if d.alerta_id == alerta.pk), None)
        if diag is None:
            causa = "sin diagnóstico"
        elif getattr(diag, "estado", "") == "en_proceso" or not diag.causa_probable:
            causa = "en proceso"  # ADR 0048: un placeholder no se publica como causa vacía
        else:
            causa = _plano(diag.causa_probable)
        lineas.append(f"- {alerta.creada_en.isoformat(timespec='seconds')} · riesgo {alerta.puntaje} / umbral {alerta.umbral} · {causa}")
    lineas += ["", "## Paros", ""]
    if not paros:
        lineas.append("Sin paros registrados.")
    for paro in paros:
        fin = paro.fin.isoformat(timespec="seconds") if paro.fin else "abierto"
        lineas.append(f"- {paro.inicio.isoformat(timespec='seconds')} → {fin} · {paro.tipo} · {_plano(paro.causa)}")
    propias = [e for e in entradas if getattr(e, "maquina_id", None) == maquina.pk]
    lineas += ["", "## Bitácora técnica", ""]
    if not propias:
        lineas.append("Sin entradas.")
    for entrada in propias:
        tipo = entrada.get_tipo_display() if hasattr(entrada, "get_tipo_display") else getattr(entrada, "tipo", "")
        lineas.append(
            f"- {entrada.creado.isoformat(timespec='seconds')} · {tipo} · {_plano(entrada.accion)}"
        )

    # RF-22: la Nota técnica es la última entrada de ese tipo, no la última actividad de la máquina.
    notas = [e for e in propias if getattr(e, "tipo", "") == "nota_tecnica"]
    mas_reciente = max(notas, key=lambda e: e.creado, default=None)
    nota = _plano(mas_reciente.accion) if mas_reciente else "Sin nota registrada"
    lineas += ["", "## Nota técnica del técnico", "", nota]

    lineas += ["", "---", "", "Datos sintéticos del simulador. No extrapolables a planta real.", ""]
    return "\n".join(lineas)
