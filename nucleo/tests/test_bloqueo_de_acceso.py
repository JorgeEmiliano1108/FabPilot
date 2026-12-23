"""P-U01 / RF-01 / DT-04 (A07:2025, API2:2023): tras 5 intentos fallidos la cuenta se bloquea 15 min [meta propuesta] y el acceso tiene
límite de ritmo por IP. El bloqueo vive en la base de datos porque gunicorn corre con varios procesos."""
from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.conftest import CLAVE

URL = "/api/v1/auth/token/"


def entrar(email, password="mal", ip=None):
    cabeceras = {"HTTP_X_FORWARDED_FOR": ip} if ip else {}
    return APIClient().post(URL, {"email": email, "password": password}, format="json", **cabeceras)


def test_el_sexto_intento_fallido_es_429_con_retry_after(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    assert [entrar(u.email).status_code for _ in range(5)] == [401] * 5
    r = entrar(u.email)
    assert r.status_code == 429 and int(r["Retry-After"]) > 0
    assert set(r.json()) == {"type", "title", "status", "detail"} and r.json()["status"] == 429


@pytest.fixture
def reloj(monkeypatch):
    """Reloj controlable del bloqueo: `reloj.avanzar(minutos)` mueve el «ahora» sin esperar."""
    class Reloj:
        ahora = timezone.now()

        def avanzar(self, minutos):
            self.ahora += timedelta(minutes=minutos)

    r = Reloj()
    monkeypatch.setattr(timezone, "now", lambda: r.ahora)
    return r


def test_con_la_cuenta_bloqueada_ni_la_contrasena_correcta_entra(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for _ in range(5):
        entrar(u.email)
    assert entrar(u.email, CLAVE).status_code == 429   # el bloqueo no sirve de oráculo para probar contraseñas


def test_pasados_15_minutos_la_cuenta_vuelve_a_entrar(crear_usuario, pyme_a, reloj):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for _ in range(5):
        entrar(u.email)
    reloj.avanzar(14)
    assert entrar(u.email, CLAVE).status_code == 429
    reloj.avanzar(2)
    assert entrar(u.email, CLAVE).status_code == 200


def test_un_acceso_correcto_reinicia_la_cuenta(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for _ in range(4):
        entrar(u.email)
    assert entrar(u.email, CLAVE).status_code == 200
    assert [entrar(u.email).status_code for _ in range(4)] == [401] * 4   # no arrastra los 4 fallos anteriores


def test_los_fallos_viejos_no_se_acumulan(crear_usuario, pyme_a, reloj):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for _ in range(4):
        entrar(u.email)
    reloj.avanzar(16)
    assert [entrar(u.email).status_code for _ in range(4)] == [401] * 4


def test_el_bloqueo_es_por_cuenta_y_no_afecta_a_otra(crear_usuario, pyme_a):
    a, b = crear_usuario(Rol.TECNICO, pyme_a, "a@prueba.mx"), crear_usuario(Rol.TECNICO, pyme_a, "b@prueba.mx")
    for _ in range(5):
        entrar(a.email)
    assert entrar(a.email).status_code == 429 and entrar(b.email, CLAVE).status_code == 200


def test_un_correo_inexistente_se_comporta_igual_y_no_se_guarda_en_claro(db):
    from aplicaciones.cuentas.models import IntentoDeAcceso
    assert [entrar("nadie@prueba.mx").status_code for _ in range(5)] == [401] * 5
    assert entrar("nadie@prueba.mx").status_code == 429                      # igual que una cuenta real: sin pista de si existe
    assert not any("@" in c for c in IntentoDeAcceso.objects.values_list("clave", flat=True))


def test_mayusculas_y_espacios_no_evaden_el_bloqueo(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for variante in (u.email.upper(), f" {u.email} ", u.email, u.email.title(), u.email.upper()):
        entrar(variante)
    assert entrar(u.email, CLAVE).status_code == 429


@pytest.mark.parametrize("cuerpo", [{}, {"email": ["a", "b"], "password": "x"}, {"email": None, "password": "x"}, {"password": "x"}])
def test_cuerpos_raros_no_rompen_el_acceso(db, cuerpo):
    r = APIClient().post(URL, cuerpo, format="json")
    assert r.status_code in (400, 401)


def test_el_limite_de_ritmo_por_ip_frena_al_atacante_y_no_a_otra_ip(db):
    atacante = "203.0.113.7"
    codigos = [entrar(f"x{i}@prueba.mx", ip=atacante).status_code for i in range(21)]   # correos distintos: no interviene el bloqueo
    assert codigos[:20] == [401] * 20 and codigos[20] == 429
    assert entrar("otro@prueba.mx", ip="198.51.100.9").status_code == 401


def test_el_refresco_tambien_tiene_limite_de_ritmo(db):
    c = APIClient()
    codigos = [c.post("/api/v1/auth/refresh/", {"refresh": "no-es-un-token"}, format="json", HTTP_X_FORWARDED_FOR="203.0.113.8").status_code
               for _ in range(31)]
    assert codigos[:30] == [401] * 30 and codigos[30] == 429


# DT-56 (decisión del 2026-12-18, ADR 0008 enmendado): el bloqueo es por cuenta e IP. Quien conozca un correo ya no bloquea a la víctima
# desde otra IP; un tope global por cuenta (50 fallos en la ventana) frena el ataque distribuido y deja un evento de alerta.
def test_cinco_fallos_desde_una_ip_no_bloquean_a_la_cuenta_desde_otra(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    assert [entrar(u.email, ip="203.0.113.20").status_code for _ in range(5)] == [401] * 5
    assert entrar(u.email, CLAVE, ip="203.0.113.20").status_code == 429     # la IP atacante sigue bloqueada
    assert entrar(u.email, CLAVE, ip="198.51.100.30").status_code == 200    # la víctima entra desde la suya


def test_el_tope_global_bloquea_la_cuenta_ante_un_ataque_distribuido_y_avisa(crear_usuario, pyme_a, caplog):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    with caplog.at_level("WARNING", logger="seguridad"):
        for n in range(10):                              # 10 IP × 5 fallos = 50: el tope global
            for _ in range(5):
                entrar(u.email, ip=f"203.0.113.{100 + n}")
    assert entrar(u.email, CLAVE, ip="198.51.100.31").status_code == 429    # ninguna IP nueva entra mientras dure
    assert "cuenta_bloqueada_global" in [r.getMessage() for r in caplog.records]


# DT-78 / T-30: la configuración se lee al usarla, no al importar. Cambiar el ajuste cambia el comportamiento sin recargar el módulo.
def test_el_umbral_del_bloqueo_se_lee_de_la_configuracion_al_usarlo(crear_usuario, pyme_a, settings):
    settings.LOGIN_MAX_FALLIDOS = 2
    u = crear_usuario(Rol.TECNICO, pyme_a)
    assert [entrar(u.email).status_code for _ in range(2)] == [401] * 2
    assert entrar(u.email).status_code == 429


def test_la_duracion_del_bloqueo_se_lee_de_la_configuracion_al_usarla(crear_usuario, pyme_a, settings, reloj):
    settings.LOGIN_BLOQUEO_MINUTOS = 1
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for _ in range(5):
        entrar(u.email)
    assert entrar(u.email, CLAVE).status_code == 429
    reloj.avanzar(2)
    assert entrar(u.email, CLAVE).status_code == 200


def test_el_tope_global_se_lee_de_la_configuracion_al_usarlo(crear_usuario, pyme_a, settings):
    settings.LOGIN_MAX_FALLIDOS_CUENTA = 3
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for n in range(3):
        entrar(u.email, ip=f"203.0.113.{n + 1}")
    assert entrar(u.email, CLAVE, ip="198.51.100.77").status_code == 429
