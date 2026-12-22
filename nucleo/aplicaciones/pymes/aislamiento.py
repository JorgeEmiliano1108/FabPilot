"""Corte de una PYME durante un incidente (DT-42, SI-06). La única pregunta que hacen las puertas de entrada."""
from .models import Pyme


def esta_aislada(pyme_id: int | None) -> bool:
    return pyme_id is not None and Pyme.objects.filter(pk=pyme_id, aislada_desde__isnull=False).exists()
