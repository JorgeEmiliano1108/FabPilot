"""Cálculo del tablero (P6, RF-10). Función pura respecto de HTTP: recibe la PYME y los filtros y devuelve números.

Sin datos no se devuelven ceros: `sin_datos` es verdadero y las métricas van en `null` (DESIGN.md P6).
"""
from calendar import monthrange
from datetime import datetime, time, timedelta
from django.utils import timezone

from aplicaciones.alertas.models import Alerta
from aplicaciones.ordenes.models import Borrador, Estado
from aplicaciones.paros.models import Paro


def _mes(mes: str | None):
    hoy = timezone.localdate()
    if mes:
        try:
            anio, numero = (int(p) for p in mes.split("-", 1))
            inicio = timezone.make_aware(datetime.combine(datetime(anio, numero, 1), time.min))
        except (ValueError, TypeError):
            return None
    else:
        inicio = timezone.make_aware(datetime.combine(hoy.replace(day=1), time.min))
    ultimo = monthrange(inicio.year, inicio.month)[1]
    fin = timezone.make_aware(datetime.combine(inicio.date().replace(day=ultimo), time.max)) + timedelta(seconds=1)
    return inicio, fin


def _horas(paro, ahora):
    return ((paro.fin or ahora) - paro.inicio).total_seconds() / 3600


def calcular_tablero(*, pyme, maquina=None, mes=None, ahora=None):
    ahora = ahora or timezone.now()
    periodo = _mes(mes)
    if periodo is None:
        periodo = _mes(None)
    inicio, fin = periodo

    def de_mes(consulta):
        return consulta.filter(inicio__gte=inicio, inicio__lt=fin)

    paros = Paro.objects.de(pyme)
    alertas = Alerta.objects.de(pyme).filter(fecha__gte=inicio, fecha__lt=fin)
    borradores = Borrador.objects.de(pyme).filter(creado_en__gte=inicio, creado_en__lt=fin)
    if maquina is not None:
        paros = paros.filter(maquina=maquina)
        alertas = alertas.filter(maquina=maquina)
        borradores = borradores.filter(maquina=maquina)
    paros = de_mes(paros).select_related("maquina")
    total = list(paros)
    no_planificados = [p for p in total if p.tipo == Paro.Tipo.NO_PLANIFICADO]
    horas_no_planificadas = sum(_horas(p, ahora) for p in no_planificados)

    if not total:
        return {
            "sin_datos": True, "mes": inicio.strftime("%Y-%m"), "maquina": maquina,
            "horas_paro_no_planificado": None, "horas_paro_no_planificado_anterior": None,
            "precision_alertas_pct": None, "mtbf_horas": None, "mttr_horas": None,
            "disponibilidad_pct": None, "dias_alerta_repuesto": None,
            "borradores_aprobados_sin_edicion_pct": None, "tendencia": [],
        }

    horas_del_mes = (fin - inicio).total_seconds() / 3600
    lista_alertas = list(alertas)
    completas = [a for a in lista_alertas if a.estado == Alerta.Estado.COMPLETA]
    aprobados = [b for b in borradores if b.estado == Estado.APROBADO.value]
    con_repuesto = [b for b in borradores if b.alerta_id and b.repuesto_id and b.alerta is not None]
    dias = [(b.creado_en - b.alerta.fecha).total_seconds() / 86400 for b in con_repuesto]

    anterior = _mes((inicio.date() - timedelta(days=1)).strftime("%Y-%m"))
    horas_anterior = 0.0
    if anterior:
        previos = Paro.objects.de(pyme).filter(inicio__gte=anterior[0], inicio__lt=anterior[1],
                                               tipo=Paro.Tipo.NO_PLANIFICADO)
        if maquina is not None:
            previos = previos.filter(maquina=maquina)
        horas_anterior = sum(_horas(p, ahora) for p in previos)

    tendencia = []
    cursor = inicio
    for _ in range(6):
        rango = _mes(cursor.strftime("%Y-%m"))
        consulta = Paro.objects.de(pyme).filter(inicio__gte=rango[0], inicio__lt=rango[1],
                                                tipo=Paro.Tipo.NO_PLANIFICADO)
        if maquina is not None:
            consulta = consulta.filter(maquina=maquina)
        tendencia.append({"mes": cursor.strftime("%Y-%m"), "horas": round(sum(_horas(p, ahora) for p in consulta), 2)})
        cursor = (cursor - timedelta(days=1)).replace(day=1)

    return {
        "sin_datos": False,
        "mes": inicio.strftime("%Y-%m"),
        "maquina": maquina,
        "horas_paro_no_planificado": round(horas_no_planificadas, 2),
        "horas_paro_no_planificado_anterior": round(horas_anterior, 2),
        "precision_alertas_pct": round(len(completas) * 100 / len(lista_alertas), 1) if lista_alertas else None,
        "mtbf_horas": round((horas_del_mes - horas_no_planificadas) / len(no_planificados), 1) if no_planificados else None,
        "mttr_horas": round(horas_no_planificadas / len(no_planificados), 2) if no_planificados else None,
        "disponibilidad_pct": round((horas_del_mes - horas_no_planificadas) * 100 / horas_del_mes, 1),
        "dias_alerta_repuesto": round(sum(dias) / len(dias), 1) if dias else None,
        "borradores_aprobados_sin_edicion_pct": round(len([b for b in aprobados if not b.editado]) * 100 / len(aprobados), 1) if aprobados else None,
        "tendencia": list(reversed(tendencia)),
    }
