"""DT-24 / ADR 0015: registro estructurado de predicciones en logs (RD-3/RD-4), sin tablas nuevas."""
import json
import logging

registro = logging.getLogger("predicciones")


class RegistroDePrediccionesEnLog:
    def registrar(self, puntaje, lecturas_ids):
        registro.info(json.dumps({
            "evento": "prediccion", "pyme_id": puntaje.pyme_id, "maquina_id": puntaje.maquina_id,
            "puntaje": puntaje.valor, "umbral": puntaje.umbral, "modelo_version": "placeholder-v1",
            "lecturas_ids": lecturas_ids, "calculado_en": puntaje.calculado_en.isoformat(),
        }, ensure_ascii=False, default=str))
