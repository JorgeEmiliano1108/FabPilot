"""Sincronizar un lote de paros nacidos en el dispositivo (HU-13 / RF-13 [propuesto]; F-3, DT-16b, P-I05).

El caso de uso no sabe de HTTP. Reglas de la Matriz §3.3: identificador UUID del dispositivo (reenviar no duplica),
dos tiempos (`captured_at` del dispositivo y `received_at` del servidor) y marca de reloj desfasado para revisión de R-01 (P-U07).
Todo el lote se procesa en una sola transacción.
"""
from datetime import timedelta
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from nucleo_comun.entorno import leer_int

from .models import Paro

DESFASE = timedelta(minutes=leer_int("RELOJ_DESFASE_MINUTOS", 5))


def sincronizar_paros(*, pyme, usuario, items) -> dict:
    """Crea los paros del lote que no existen aún. Devuelve conteos y los rechazados por máquina ajena."""
    from aplicaciones.activos.models import Maquina

    creados = ya_existentes = 0
    rechazados = []
    ahora = timezone.now()
    with transaction.atomic():
        vistos = set()
        for item in items:
            uuid_cliente = UUID(str(item["uuid_cliente"]))
            if uuid_cliente in vistos:                     # UUID repetido dentro del mismo lote
                ya_existentes += 1
                continue
            vistos.add(uuid_cliente)
            maquina_id = item["maquina_id"]
            if not Maquina.objects.de(pyme).filter(pk=maquina_id).exists():
                rechazados.append(str(uuid_cliente))       # BOLA: la máquina ajena no existe para esta PYME
                continue
            capturado = item["captured_at"]
            _, creado = Paro.objects.sin_filtro_de_pyme().get_or_create(
                uuid_cliente=uuid_cliente,
                defaults=dict(
                    pyme=pyme, maquina_id=maquina_id, inicio=item["inicio"], fin=item.get("fin"),
                    tipo=item["tipo"], causa=item["causa"], captured_at=capturado,
                    registrado_por=usuario, reloj_desfasado=abs(ahora - capturado) > DESFASE,
                ),
            )
            if creado:
                creados += 1
            else:
                ya_existentes += 1
    return {"creados": creados, "ya_existentes": ya_existentes, "rechazados": rechazados}
