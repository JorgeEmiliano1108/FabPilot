"""C-04 persiste su Diagnóstico en C-03: SA-02 con alcance `diagnosticos:crear` (ADR 0006).

La PYME y la máquina salen del token; la evidencia se guarda como foto del momento,
ya enmascarada, con resumen y fecha para que la app no muestre IDs crudos.
"""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from aplicaciones.paros.models import Paro
from tests.claves import ClienteDeServicio


def cliente_de(pyme_id, alcance="diagnosticos:crear", cuenta="SA-02"):
    return ClienteDeServicio(cuenta, scope=alcance, pyme=pyme_id)


def crear_alerta(pyme, maquina):
    return Alerta.objects.create(pyme=pyme, maquina=maquina, puntaje=Decimal("0.82"), umbral=Decimal("0.70"))


def test_el_diagnostico_real_esta_en_la_api_de_la_alerta(pyme_a, maquina_a, crear_usuario):
    alerta = crear_alerta(pyme_a, maquina_a)
    inicio = timezone.now() - timedelta(hours=1)
    paro = Paro.objects.create(
        pyme=pyme_a, maquina=maquina_a, inicio=inicio, fin=inicio + timedelta(minutes=30),
        tipo="no_planificado", causa="Ruido en husillo", captured_at=inicio,
        registrado_por=crear_usuario("R-04", pyme_a),
    )

    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/", {
        "alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "estado": "completo",
        "causa_probable": "Desgaste del rodamiento del husillo", "traza_id": "t" * 32,
        "evidencia": [
            {"referencia": "L-20481", "tipo": "lectura", "resumen": "Temperatura 82 °C", "fecha": "2026-11-30T10:00:00"},
            {"referencia": f"P-{paro.pk}", "tipo": "paro", "resumen": "Ruido en husillo", "fecha": inicio.isoformat()},
        ],
    }, format="json")

    assert r.status_code == 201, r.content
    diagnostico = Alerta.objects.de(pyme_a).get(pk=alerta.pk).diagnostico
    assert diagnostico.estado == "completo"
    assert diagnostico.causa_probable == "Desgaste del rodamiento del husillo"
    assert diagnostico.traza_id == "t" * 32
    assert sorted((e.tipo, e.referencia, e.resumen) for e in Evidencia.objects.de(pyme_a).filter(diagnostico=diagnostico)) == [
        ("lectura", "L-20481", "Temperatura 82 °C"),
        ("paro", f"P-{paro.pk}", "Ruido en husillo"),
    ]


def test_una_referencia_de_otra_pyme_se_rechaza_sin_escribir(pyme_a, pyme_b, maquina_a, maquina_b, crear_usuario):
    alerta = crear_alerta(pyme_a, maquina_a)
    inicio = timezone.now() - timedelta(hours=1)
    paro_ajeno = Paro.objects.create(
        pyme=pyme_b, maquina=maquina_b, inicio=inicio, fin=inicio + timedelta(minutes=30),
        tipo="no_planificado", causa="Ajena", captured_at=inicio,
        registrado_por=crear_usuario("R-04", pyme_b, email="otro@prueba.mx"),
    )

    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/", {
        "alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "estado": "completo",
        "causa_probable": "Causa con evidencia ajena", "traza_id": "t" * 32,
        "evidencia": [{"referencia": f"P-{paro_ajeno.pk}", "tipo": "paro", "resumen": "Ajena"}],
    }, format="json")

    assert r.status_code == 422
    assert not Diagnostico.objects.de(pyme_a).filter(alerta=alerta).exists()
    assert not Evidencia.objects.de(pyme_a).exists()


def test_solo_sa02_con_el_alcance_puede_persistir(pyme_a, maquina_a):
    alerta = crear_alerta(pyme_a, maquina_a)
    cuerpo = {"alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "estado": "completo"}

    assert cliente_de(pyme_a.pk, cuenta="SA-01").post("/api/interno/v1/diagnosticos/", cuerpo, format="json").status_code in (401, 403)
    assert cliente_de(pyme_a.pk, alcance="alertas:crear").post("/api/interno/v1/diagnosticos/", cuerpo, format="json").status_code == 403
    assert not Diagnostico.objects.de(pyme_a).exists()


def test_alerta_de_otra_pyme_no_se_puede_tocar(pyme_a, pyme_b, maquina_a, maquina_b):
    ajena = crear_alerta(pyme_b, maquina_b)
    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/", {
        "alerta_id": ajena.pk, "maquina_id": maquina_b.pk, "estado": "completo",
    }, format="json")
    assert r.status_code == 404
    assert not Diagnostico.objects.de(pyme_b).exists()


def test_maquina_cruzada_y_referencia_inventada_se_rechazan(pyme_a, maquina_a, maquina_b):
    alerta = crear_alerta(pyme_a, maquina_a)
    base = {"alerta_id": alerta.pk, "estado": "completo"}

    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/", {**base, "maquina_id": maquina_b.pk}, format="json")
    assert r.status_code == 422

    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/", {
        **base, "maquina_id": maquina_a.pk, "estado": "completo",
        "evidencia": [{"referencia": "X-1", "tipo": "lectura"}],
    }, format="json")
    assert r.status_code == 422
    assert not Diagnostico.objects.de(pyme_a).exists()


def test_una_cita_de_manual_aprobado_se_puede_persistir(pyme_a, maquina_a):
    alerta = crear_alerta(pyme_a, maquina_a)
    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/", {
        "alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "estado": "completo",
        "causa_probable": "Cambio de aceite indicado en el manual", "traza_id": "m" * 32,
        "evidencia": [{"referencia": "M-11#p14", "tipo": "manual", "resumen": "Cambiar aceite cada 500 h",
                       "fecha": "2026-11-02", "fuente": "Manual Haas", "pagina": 14}],
    }, format="json")

    assert r.status_code == 201, r.content
    cita = Evidencia.objects.de(pyme_a).get(diagnostico__alerta=alerta)
    assert (cita.referencia, cita.tipo, cita.resumen, cita.fuente, cita.pagina) == (
        "M-11#p14", "manual", "Cambiar aceite cada 500 h", "Manual Haas", 14)


def test_reintentar_la_misma_alerta_no_duplica(pyme_a, maquina_a):
    alerta = crear_alerta(pyme_a, maquina_a)
    cuerpo = {
        "alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "estado": "completo",
        "causa_probable": "Rodamiento desgastado", "traza_id": "t" * 32,
        "evidencia": [{"referencia": "L-20481", "tipo": "lectura", "resumen": "Temperatura 82 °C"}],
    }
    cliente = cliente_de(pyme_a.pk)

    assert cliente.post("/api/interno/v1/diagnosticos/", cuerpo, format="json").status_code == 201
    assert cliente.post("/api/interno/v1/diagnosticos/", {**cuerpo, "estado": "incompleto"}, format="json").status_code == 200

    diagnostico = Diagnostico.objects.de(pyme_a).get(alerta=alerta)
    assert diagnostico.estado == "completo"  # el primer resultado gana
    assert Evidencia.objects.de(pyme_a).filter(diagnostico=diagnostico).count() == 1


def test_convertir_el_placeholder_en_resultado_final_no_borra_nada(pyme_a, maquina_a, monkeypatch):
    """DT-115: `svc_django` solo tiene SELECT, INSERT y UPDATE (DT-97); un DELETE aquí daba 500 en la base real."""
    from django.db.models.query import QuerySet
    alerta = crear_alerta(pyme_a, maquina_a)
    Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, estado="en_proceso", traza_id="t" * 32)

    def sin_borrar(*_a, **_k):
        raise AssertionError("svc_django no puede ejecutar DELETE")
    monkeypatch.setattr(QuerySet, "delete", sin_borrar)

    cuerpo = {"alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "estado": "completo", "causa_probable": "Rodamiento desgastado",
              "traza_id": "t" * 32, "evidencia": [{"referencia": "L-20481", "tipo": "lectura", "resumen": "Temperatura 82 °C"}]}
    r = cliente_de(pyme_a.pk).post("/api/interno/v1/diagnosticos/", cuerpo, format="json")

    assert r.status_code == 201
    diagnostico = Diagnostico.objects.de(pyme_a).get(alerta=alerta)
    assert diagnostico.estado == "completo"
    assert [e.referencia for e in Evidencia.objects.de(pyme_a).filter(diagnostico=diagnostico)] == ["L-20481"]
