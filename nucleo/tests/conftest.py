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
    """Un borrador de la PYME y máquina dadas. Se crea con el ORM porque el endpoint de T-05 llega en v0.2 (D-24)."""
    def _crear(pyme, maquina, **extra):
        from aplicaciones.ordenes.models import Borrador
        datos = dict(pyme=pyme, maquina=maquina, descripcion="Rodamiento 6204", cantidad=2, monto=Decimal("850.00"),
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
