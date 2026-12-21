"""S7 · Enmascarado y métricas tipo Lanham (ADR 0047). Solo datos guardados en C-03."""
import re
from typing import Any

from django.apps import apps

CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TELEFONO = re.compile(r"(?<!\d)(?:\+?52[\s-]?)?\d{2,3}[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)")


def enmascarar(texto: str, pyme: Any) -> str:
    """Igual criterio que C-04: correos, teléfonos y nombres de la PYME antes de guardar o exportar."""
    limpio = CORREO.sub("[correo]", texto or "")
    limpio = TELEFONO.sub("[teléfono]", limpio)
    usuario = apps.get_model("cuentas", "Usuario")
    for nombre in usuario.objects.filter(pyme=pyme).values_list("nombre", flat=True):
        if nombre:
            limpio = re.sub(re.escape(nombre), "[persona]", limpio, flags=re.IGNORECASE)
    # Nombres no registrados: secuencia de dos o tres palabras con mayúscula inicial.
    limpio = re.sub(r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){1,2}\b", "[persona]", limpio)
    return limpio[:500]


def _p95(valores: list[int]) -> int | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    indice = max(0, (len(ordenados) * 95 + 99) // 100 - 1)
    return ordenados[indice]


def metricas(pyme: Any) -> dict[str, Any]:
    diagnostico = apps.get_model("alertas", "Diagnostico")
    evidencia = apps.get_model("alertas", "Evidencia")
    feedback = apps.get_model("feedback", "Feedback")

    total = diagnostico.objects.de(pyme).count()
    conteos = {estado: diagnostico.objects.de(pyme).filter(estado=estado).count()
               for estado in ("completo", "incompleto", "sin_evidencia_suficiente", "en_proceso")}
    completos = conteos["completo"]
    citados = (evidencia.objects.de(pyme)
               .filter(diagnostico__estado="completo")
               .exclude(fuente="")
               .values("diagnostico_id").distinct().count())
    citas_validas = round(100.0 * citados / completos, 1) if completos else 0.0

    def conteo(tipo: str, valor: str) -> int:
        return feedback.objects.de(pyme).filter(tipo=tipo, valor=valor).count()

    util, no_util = conteo("utilidad", "util"), conteo("utilidad", "no_util")
    correcto, incorrecto = conteo("repuesto", "correcto"), conteo("repuesto", "incorrecto")
    return {
        "diagnosticos": {"total": total, **conteos, "completos": conteos["completo"],
                         "incompletos": conteos["incompleto"], "sin_evidencia": conteos["sin_evidencia_suficiente"]},
        "citas_validas_pct": citas_validas,
        "utilidad": {"util": util, "no_util": no_util,
                     "ratio": round(util / (util + no_util), 3) if util + no_util else None},
        "correccion_repuesto": {"correcto": correcto, "incorrecto": incorrecto,
                                "ratio": round(correcto / (correcto + incorrecto), 3)
                                if correcto + incorrecto else None},
        "latencia_p95_ms": _p95(list(diagnostico.objects.de(pyme).exclude(duracion_ms=0)
                                     .values_list("duracion_ms", flat=True))),
    }
