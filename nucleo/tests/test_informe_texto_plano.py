"""P-U13 · RF-22 / LLM05: el informe se descarga y se comparte; el texto libre llega como texto plano."""
from datetime import datetime, timezone
from types import SimpleNamespace

from aplicaciones.reportes.plantilla import generar


AHORA = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def test_el_informe_no_publica_enlaces_ni_etiquetas_del_texto_libre():
    maquina = SimpleNamespace(pk=1, nombre="Prensa 1", marca="Haas", modelo="VF-2", numero_serie="ABC123456")
    pyme = SimpleNamespace(nombre="Metal Bajío")
    alerta = SimpleNamespace(pk=9, creada_en=AHORA, puntaje=0.9, umbral=0.7)
    diagnostico = SimpleNamespace(
        alerta_id=9,
        causa_probable="Desgaste [ver más](https://ejemplo.mx/instrucciones) en husillo\n<script>alert(1)</script>",
    )
    paro = SimpleNamespace(inicio=AHORA, fin=None, tipo="no_planificado", causa="Ruido [x](https://ejemplo.mx)")
    entrada = SimpleNamespace(maquina_id=1, creado=AHORA, accion="Nota [x](https://ejemplo.mx)")

    informe = generar(pyme=pyme, maquina=maquina, alertas=[alerta], diagnosticos=[diagnostico],
                      paros=[paro], entradas=[entrada])

    assert "](" not in informe and "https://" not in informe and "<script>" not in informe
    assert "Desgaste" in informe and "husillo" in informe and "Nota" in informe


def test_un_diagnostico_en_proceso_no_se_muestra_vacio_en_el_informe():
    maquina = SimpleNamespace(pk=1, nombre="Prensa 1", marca="Haas", modelo="VF-2", numero_serie="ABC123456")
    pyme = SimpleNamespace(nombre="Metal Bajío")
    alerta = SimpleNamespace(pk=9, creada_en=AHORA, puntaje=0.9, umbral=0.7)
    diagnostico = SimpleNamespace(alerta_id=9, estado="en_proceso", causa_probable="")

    informe = generar(pyme=pyme, maquina=maquina, alertas=[alerta], diagnosticos=[diagnostico], paros=[], entradas=[])

    assert "en proceso" in informe
