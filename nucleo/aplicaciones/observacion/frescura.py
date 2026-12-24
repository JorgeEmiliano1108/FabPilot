"""Frescura del pipeline de predicción (ND-04, rebanada 09).

El panel del Administrador mostraba «operativo» porque `/salud` responde, no porque el pipeline
trabaje. Aquí se compara el último Puntaje de riesgo de cada Máquina activa (con Lecturas
recientes) contra el plazo de dos intervalos del timer (30 min).

Reglas, cada una con su prueba:
- Máquina sin Lecturas recientes: no evalúa nada nuevo; su Puntaje viejo no es un parón.
- Máquina con Lecturas y sin Puntaje: el pipeline nunca la procesó; es fallo aunque las
  Lecturas sean viejas.
- Evaluación sin Alerta: no es fallo (C-05 deja Puntaje aunque no supere el umbral).

El aviso se escribe como `EventoDeComponente` (el canal del panel) y se deduplica por hora:
el timer corre cada 15 min y un parón no debe llenar el panel de eventos idénticos. No lleva
nombre de PYME ni de Máquina.
"""
from datetime import datetime, timedelta

from django.utils import timezone

from aplicaciones.activos import cliente_telemetria
from aplicaciones.pymes.models import Pyme

from . import cliente_prediccion
from .models import EventoDeComponente

PLAZO_MINUTOS = 30  # dos intervalos de ms-prediccion.timer (15 min)
COMPONENTE = "Predicción"


def verificar(ahora: datetime | None = None, plazo_minutos: int = PLAZO_MINUTOS) -> dict:
    ahora = ahora or timezone.now()
    limite = ahora - timedelta(minutes=plazo_minutos)
    atrasadas: list[tuple[int, int]] = []
    sin_puntaje: list[tuple[int, int]] = []
    al_dia = 0
    for pyme in Pyme.objects.all():
        for maquina_id, ultima_lectura in sorted(cliente_telemetria.ultimas(pyme.pk).items()):
            puntaje = cliente_prediccion.ultimo_puntaje(pyme.pk, maquina_id)
            if puntaje is None:
                sin_puntaje.append((pyme.pk, maquina_id))
            elif ultima_lectura >= limite and puntaje < limite:
                atrasadas.append((pyme.pk, maquina_id))
            else:
                al_dia += 1
    ok = not atrasadas and not sin_puntaje
    if not ok:
        _avisar(atrasadas, sin_puntaje, plazo_minutos)
    return {"ok": ok, "al_dia": al_dia, "atrasadas": atrasadas, "sin_puntaje": sin_puntaje}


def _avisar(atrasadas: list, sin_puntaje: list, plazo_minutos: int) -> None:
    if EventoDeComponente.objects.filter(
            componente=COMPONENTE, nivel="aviso", creado__gte=timezone.now() - timedelta(hours=1)).exists():
        return
    partes = []
    if atrasadas:
        partes.append(f"{len(atrasadas)} Máquina(s) con Puntaje de más de {plazo_minutos} min")
    if sin_puntaje:
        partes.append(f"{len(sin_puntaje)} Máquina(s) con Lecturas y sin Puntaje")
    EventoDeComponente.objects.create(
        componente=COMPONENTE, nivel="aviso", mensaje=("Frescura: " + "; ".join(partes))[:200],
    )
