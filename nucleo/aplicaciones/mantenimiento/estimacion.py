"""Estimación de cada Máquina de una PYME (ADR 0069). La usan la lista de Mantenimiento, el plan y los avisos diarios:
una sola fuente para que las tres digan la misma fecha. Las consultas no crecen con el número de Máquinas."""
from dataclasses import dataclass
from datetime import date
from typing import Any

from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta
from aplicaciones.componentes.models import FichaDeModelo
from aplicaciones.paros.models import Paro

from .plan import calcular_plan
from .prediccion import Prediccion, predecir
from .riesgo import intervalo, nivel_de_alerta


@dataclass(frozen=True)
class Estimacion:
    maquina: Maquina
    prediccion: Prediccion
    fecha_base: date | None       # compra o último paro planificado, lo más reciente
    nivel: str
    tiene_alerta: bool
    tareas_de_ficha: list


def estimar(pyme: Any, *, maquinas: list[Maquina] | None = None, hoy: date | None = None) -> list[Estimacion]:
    """Las estimaciones de la PYME, primero las que tocan antes y al final las que no tienen fecha."""
    hoy = hoy or timezone.localdate()
    if maquinas is None:
        maquinas = list(Maquina.objects.de(pyme))
    ids = [m.pk for m in maquinas]
    fallas: dict[int, list] = {}
    revisiones: dict[int, date] = {}
    for maquina_id, tipo, inicio, fin in (Paro.analizables(pyme).filter(maquina_id__in=ids)
                                          .values_list("maquina_id", "tipo", "inicio", "fin")):
        if tipo == Paro.Tipo.NO_PLANIFICADO:
            fallas.setdefault(maquina_id, []).append((inicio, fin))
        elif fin:
            dia = timezone.localdate(fin)
            revisiones[maquina_id] = max(dia, revisiones.get(maquina_id, dia))
    fichas = {(f.marca, f.modelo): f.mantenimiento or []
              for f in FichaDeModelo.objects.de(pyme).filter(aprobado=True, activo=True)}
    alertas = {a.maquina_id: a for a in Alerta.objects.de(pyme).filter(maquina_id__in=ids)
               .order_by("maquina_id", "-creada_en", "-pk").distinct("maquina_id")}

    resultado = []
    for maquina in maquinas:
        revision = revisiones.get(maquina.pk)
        base = max(filter(None, (maquina.fecha_compra, revision)), default=None)
        tareas = fichas.get((maquina.marca, maquina.modelo), []) if maquina.marca and maquina.modelo else []
        nivel = nivel_de_alerta(alertas.get(maquina.pk))
        fecha_del_plan, origen = _fecha_del_plan(maquina, base, tareas, nivel, hoy)
        prediccion = predecir(
            fecha_compra=maquina.fecha_compra, fecha_del_plan=fecha_del_plan, origen_del_plan=origen,
            ultima_revision=revision, fallas=fallas.get(maquina.pk, []), costo_hora=maquina.costo_hora_paro, hoy=hoy)
        resultado.append(Estimacion(maquina, prediccion, base, nivel, maquina.pk in alertas, tareas))
    return sorted(resultado, key=lambda e: (e.prediccion.fecha is None, e.prediccion.fecha or date.max, e.maquina.nombre))


def _fecha_del_plan(maquina: Maquina, base: date | None, tareas: list, nivel: str, hoy: date) -> tuple[date | None, str]:
    """La tarea más próxima de la Ficha aprobada; si ninguna tiene fecha, el intervalo por defecto."""

    def fecha_de(lista: list) -> date | None:
        plan = calcular_plan(maquina_id=maquina.pk, marca=maquina.marca, modelo=maquina.modelo,
                             fecha_compra=maquina.fecha_compra, fecha_base=base, tareas=lista, nivel=nivel, hoy=hoy,
                             intervalo_por_defecto=intervalo())
        return min((t.fecha_sugerida for t in plan.tareas if t.fecha_sugerida), default=None)

    de_la_ficha = fecha_de(tareas) if tareas else None
    return (de_la_ficha, "ficha") if de_la_ficha else (fecha_de([]), "intervalo_por_defecto")
