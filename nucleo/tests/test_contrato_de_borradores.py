"""ADR 0066: para decidir con la causa y la evidencia a la vista, el borrador dice de qué Alerta nace."""
import os
from pathlib import Path

from aplicaciones.cuentas.models import Rol

from .contrato_openapi import ContratoOpenApi

CONTRATO = Path(os.environ.get("CONTRATOS_DIR", Path(__file__).resolve().parents[2] / "docs" / "contratos")) / "nucleo.openapi.yaml"


def test_un_borrador_dice_de_que_alerta_nace_y_cumple_su_contrato(cliente_de, crear_usuario, crear_borrador, pyme_a, maquina_a):
    borrador = crear_borrador(pyme_a, maquina_a)

    respuesta = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get("/api/v1/borradores/")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert [b["alerta"] for b in cuerpo["results"]] == [borrador.alerta_id]
    assert ContratoOpenApi(CONTRATO).verificar("GET", "/api/v1/borradores/", {}, None, 200, cuerpo) == []
