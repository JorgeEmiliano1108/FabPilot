"""ADR 0069 por la API: el Técnico da de alta, anota el costo y ve cuándo revisar y cuánto cuesta el paro."""
from datetime import date, timedelta
from decimal import Decimal

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol

LISTA = "/api/v1/mantenimiento/"
MAQUINAS = "/api/v1/maquinas/"


def tecnico(crear_usuario, cliente_de, pyme):
    usuario = crear_usuario(Rol.TECNICO, pyme)
    return usuario, cliente_de(usuario)


def maquina(pyme, nombre, **extra):
    return Maquina.objects.create(pyme=pyme, nombre=nombre, umbral=Decimal("0.70"), **extra)


def paro(maq, usuario, hace_dias, horas, tipo=Paro.Tipo.NO_PLANIFICADO):
    inicio = timezone.now() - timedelta(days=hace_dias)
    return Paro.objects.create(pyme=maq.pyme, maquina=maq, inicio=inicio, fin=inicio + timedelta(hours=horas), tipo=tipo,
                               causa="falla", captured_at=inicio, registrado_por=usuario)


def test_el_alta_exige_la_fecha_de_compra(crear_usuario, cliente_de, pyme_a):
    _, cliente = tecnico(crear_usuario, cliente_de, pyme_a)
    r = cliente.post(MAQUINAS, {"nombre": "Prensa"}, format="json")
    assert r.status_code == 422 and "fecha_compra" in r.json()["campos"]


def test_el_tecnico_anota_el_costo_por_hora_y_ve_la_estimacion(crear_usuario, cliente_de, pyme_a):
    usuario, cliente = tecnico(crear_usuario, cliente_de, pyme_a)
    r = cliente.post(MAQUINAS, {"nombre": "Prensa", "fecha_compra": "2025-01-10", "costo_hora_paro": "800"}, format="json")
    assert r.status_code == 201
    prensa = Maquina.objects.de(pyme_a).get(pk=r.json()["id"])
    paro(prensa, usuario, hace_dias=10, horas=2)

    fila, = cliente.get(LISTA).json()["maquinas"]

    assert fila["nombre"] == "Prensa" and fila["costo_hora_paro"] == "800.00"
    assert fila["horas_estimadas"] == "2.0" and fila["costo_estimado"] == "1600.00"
    assert fila["estado"] == "vencido" and fila["base"] == "intervalo_por_defecto" and fila["faltan"] == []


def test_se_corrigen_los_datos_de_una_maquina_ya_registrada(crear_usuario, cliente_de, pyme_a):
    _, cliente = tecnico(crear_usuario, cliente_de, pyme_a)
    vieja = maquina(pyme_a, "Torno")
    assert cliente.get(LISTA).json()["maquinas"][0]["faltan"] == ["fecha_compra", "costo_hora", "paros"]

    for prohibido in ({"umbral": "0.10"}, {"nombre": "Otro"}, {"costo_hora_paro": "1", "umbral": "0.10"}):
        assert cliente.patch(f"{MAQUINAS}{vieja.pk}/", prohibido, format="json").status_code == 422, prohibido
    r = cliente.patch(f"{MAQUINAS}{vieja.pk}/", {"fecha_compra": "2026-01-15", "costo_hora_paro": "350.50"}, format="json")

    vieja.refresh_from_db()
    assert r.status_code == 200
    assert (vieja.fecha_compra, vieja.costo_hora_paro) == (date(2026, 1, 15), Decimal("350.50"))
    assert (vieja.umbral, vieja.nombre) == (Decimal("0.70"), "Torno"), "solo se editan esos dos datos (RF-03)"


def test_no_admite_costos_negativos_ni_fechas_futuras(crear_usuario, cliente_de, pyme_a):
    _, cliente = tecnico(crear_usuario, cliente_de, pyme_a)
    m = maquina(pyme_a, "Torno")
    manana = (timezone.localdate() + timedelta(days=1)).isoformat()
    for cuerpo in ({"costo_hora_paro": "-1"}, {"fecha_compra": manana}, {"fecha_compra": None}):
        assert cliente.patch(f"{MAQUINAS}{m.pk}/", cuerpo, format="json").status_code == 422, cuerpo


def test_otra_pyme_no_ve_ni_edita_la_maquina(crear_usuario, cliente_de, pyme_a, pyme_b):
    _, ajeno = tecnico(crear_usuario, cliente_de, pyme_b)
    m = maquina(pyme_a, "Torno", fecha_compra=date(2026, 1, 1))
    assert ajeno.get(LISTA).json()["maquinas"] == []
    assert ajeno.patch(f"{MAQUINAS}{m.pk}/", {"costo_hora_paro": "1"}, format="json").status_code == 404


def test_van_primero_las_que_tocan_antes_y_al_final_las_sin_fecha(crear_usuario, cliente_de, pyme_a):
    _, cliente = tecnico(crear_usuario, cliente_de, pyme_a)
    hoy = timezone.localdate()
    maquina(pyme_a, "Sin fecha")
    maquina(pyme_a, "Nueva", fecha_compra=hoy)
    maquina(pyme_a, "Vieja", fecha_compra=hoy - timedelta(days=400))
    assert [f["nombre"] for f in cliente.get(LISTA).json()["maquinas"]] == ["Vieja", "Nueva", "Sin fecha"]


def test_un_paro_planificado_cerrado_recalcula_la_fecha(crear_usuario, cliente_de, pyme_a):
    usuario, cliente = tecnico(crear_usuario, cliente_de, pyme_a)
    m = maquina(pyme_a, "Torno", fecha_compra=timezone.localdate() - timedelta(days=400))
    assert cliente.get(LISTA).json()["maquinas"][0]["estado"] == "vencido"
    paro(m, usuario, hace_dias=1, horas=1, tipo=Paro.Tipo.PLANIFICADO)
    fila = cliente.get(LISTA).json()["maquinas"][0]
    assert fila["estado"] == "al_dia" and fila["faltan"] == ["costo_hora", "paros"]


def test_las_consultas_no_crecen_con_las_maquinas(crear_usuario, cliente_de, pyme_a):
    usuario, cliente = tecnico(crear_usuario, cliente_de, pyme_a)

    def consultas():
        with CaptureQueriesContext(connection) as captura:
            assert cliente.get(LISTA).status_code == 200
        return len(captura)

    paro(maquina(pyme_a, "M0", fecha_compra=date(2026, 1, 1)), usuario, 5, 1)
    con_una = consultas()
    for i in range(1, 12):
        paro(maquina(pyme_a, f"M{i}", fecha_compra=date(2026, 1, 1), marca="Haas", modelo="VF-2"), usuario, 5, 1)
    assert consultas() == con_una
