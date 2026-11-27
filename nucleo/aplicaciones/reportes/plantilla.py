"""Plantilla determinista del informe técnico (RF-22). Markdown, sin PDF en Flutter.

El contenido sale solo de datos de la PYME y `numero_serie` se enmascara: el informe
se descarga y se comparte fuera de la app, así que no puede exponer el identificador
completo (RNF-06, M-6).
"""
import re
from datetime import datetime, timezone


CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def _sin_correos(texto: str) -> str:
    """El informe se descarga y se comparte fuera de la app: ningún correo sale en él."""
    return CORREO.sub("[correo omitido]", texto)


def enmascarar_serie(numero_serie: str | None) -> str:
    if not numero_serie:
        return "—"
    if len(numero_serie) <= 4:
        return "*" * len(numero_serie)
    return f"{'*' * (len(numero_serie) - 4)}{numero_serie[-4:]}"


def generar(*, pyme, maquina, alertas, diagnosticos, paros, entradas) -> str:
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
        causa = diag.causa_probable if diag else "sin diagnóstico"
        lineas.append(f"- {alerta.creada_en.isoformat(timespec='seconds')} · riesgo {alerta.puntaje} / umbral {alerta.umbral} · {causa}")
    lineas += ["", "## Paros", ""]
    if not paros:
        lineas.append("Sin paros registrados.")
    for paro in paros:
        fin = paro.fin.isoformat(timespec="seconds") if paro.fin else "abierto"
        lineas.append(f"- {paro.inicio.isoformat(timespec='seconds')} → {fin} · {paro.tipo} · {paro.causa}")
    propias = [e for e in entradas if getattr(e, "maquina_id", None) == maquina.pk]
    lineas += ["", "## Bitácora técnica", ""]
    if not propias:
        lineas.append("Sin entradas.")
    for entrada in propias:
        lineas.append(f"- {entrada.creado.isoformat(timespec='seconds')} · {_sin_correos(entrada.accion)}")

    mas_reciente = max(propias, key=lambda e: e.creado, default=None)
    nota = _sin_correos(mas_reciente.accion) if mas_reciente else "Sin nota registrada"
    lineas += ["", "## Nota técnica del técnico", "", nota]

    lineas += ["", "---", "", "Datos sintéticos del simulador. No extrapolables a planta real.", ""]
    return "\n".join(lineas)
