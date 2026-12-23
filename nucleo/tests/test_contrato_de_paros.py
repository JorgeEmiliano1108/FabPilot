"""DT-133: lo que responde el historial de Paros es lo que declara el contrato publicado.

La app leyó `maquina` donde llega `maquina_id` (DT-131): con un contrato falso, nadie podía saber cuál valía.
"""
import os
from datetime import UTC, datetime
from pathlib import Path

from aplicaciones.cuentas.models import Rol
from aplicaciones.paros.models import Paro

from .contrato_openapi import ContratoOpenApi

CONTRATO = Path(os.environ.get("CONTRATOS_DIR", Path(__file__).resolve().parents[2] / "docs" / "contratos")) / "nucleo.openapi.yaml"


def test_el_historial_de_paros_cumple_su_contrato(cliente_de, crear_usuario, maquina_a):
    tecnico_a = crear_usuario(Rol.TECNICO, maquina_a.pyme)
    Paro.objects.create(pyme=maquina_a.pyme, maquina=maquina_a, registrado_por=tecnico_a, tipo="planificado", causa="Ajuste",
                        inicio=datetime(2026, 12, 22, 10, tzinfo=UTC), captured_at=datetime(2026, 12, 22, 10, tzinfo=UTC))

    respuesta = cliente_de(tecnico_a).get("/api/v1/paros/")

    assert ContratoOpenApi(CONTRATO).verificar("GET", "/api/v1/paros/", {}, None, 200, respuesta.json()) == []
