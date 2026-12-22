from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from aplicaciones.activos.models import Maquina
from aplicaciones.cuentas.models import Usuario
from aplicaciones.pymes.models import Pyme
from tests.claves import publicas


@pytest.fixture(autouse=True)
def limite_de_ritmo_limpio():
    """El límite de ritmo guarda sus contadores en la caché del proceso: sin esto, unas pruebas agotarían el de otras."""
    from django.core.cache import cache
    cache.clear()


@pytest.fixture(autouse=True)
def claves_de_servicio(settings):
    """ADR 0006 v2: el núcleo verifica tokens de SA-02 y SA-03 con sus públicas; los pares se generan en memoria."""
    settings.CLAVES_SERVICIO = publicas("SA-02", "SA-03")


@pytest.fixture
def pyme_a(db):
    return Pyme.objects.create(nombre="Metalmecánica del Bajío S.A. de C.V.", limite_monto=Decimal("20000.00"))


@pytest.fixture
def pyme_b(db):
    return Pyme.objects.create(nombre="Otra PYME ficticia", limite_monto=Decimal("5000.00"))


@pytest.fixture
def maquina_a(pyme_a):
    return Maquina.objects.create(pyme=pyme_a, nombre="Torno CNC 03", umbral=Decimal("0.70"))


@pytest.fixture
def maquina_b(pyme_b):
    return Maquina.objects.create(pyme=pyme_b, nombre="Torno ajeno", umbral=Decimal("0.60"))


CLAVE = "contrasena-solo-para-pruebas-1"


@pytest.fixture
def crear_borrador(db):
    """Un borrador de la PYME y máquina dadas, originado en una Alerta y un Repuesto (ADR 0029)."""
    def _crear(pyme, maquina, **extra):
        from uuid import uuid4

        from aplicaciones.alertas.models import Alerta
        from aplicaciones.componentes.models import Repuesto
        from aplicaciones.ordenes.models import Borrador

        alerta = extra.pop("alerta", None) or Alerta.objects.create(
            pyme=pyme, maquina=maquina, puntaje=Decimal("0.82"), umbral=Decimal("0.70"),
        )
        repuesto = extra.pop("repuesto", None) or Repuesto.objects.create(
            pyme=pyme, nombre=f"Rodamiento {uuid4().hex[:8]}", precio=Decimal("850.00"),
        )
        datos = dict(pyme=pyme, maquina=maquina, alerta=alerta, repuesto=repuesto,
                     descripcion="Rodamiento 6204", cantidad=2, monto=Decimal("850.00"),
                     creado_por_tipo="cuenta_de_servicio", creado_por="SA-02") | extra
        return Borrador.objects.create(**datos)
    return _crear


@pytest.fixture
def crear_usuario(db):
    def _crear(rol, pyme, email=None):
        return Usuario.objects.create_user(
            email or f"{rol.lower()}@prueba.mx", CLAVE, nombre=f"Usuario {rol}", rol=rol, pyme=pyme
        )
    return _crear


@pytest.fixture
def cliente_de(db):
    """Cliente autenticado con un token real emitido por el endpoint de acceso (no force_authenticate)."""
    def _cliente(usuario):
        c = APIClient()
        r = c.post("/api/v1/auth/token/", {"email": usuario.email, "password": CLAVE}, format="json")
        assert r.status_code == 200, r.content
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
        return c
    return _cliente


@pytest.fixture()
def c10(monkeypatch):
    """C-10 en memoria (DT-124): C-03 solo habla con él por HTTP."""
    from aplicaciones.conocimiento import repositorio
    from tests.c10_falso import C10Falso

    falso = C10Falso()
    monkeypatch.setattr(repositorio, "_URL", "https://ms-conocimiento:8000")
    monkeypatch.setattr(repositorio.cliente_interno, "pedir", falso.pedir)
    return falso
