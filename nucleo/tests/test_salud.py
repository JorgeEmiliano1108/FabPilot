"""Bala trazadora de C-03: la app arranca y responde sin sesión, sin revelar detalles internos."""
import pytest


@pytest.mark.django_db
def test_salud_responde_sin_credenciales(client):
    r = client.get("/api/v1/salud")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok"}


@pytest.mark.django_db
def test_salud_admite_la_barra_final(client):
    """El enlace se abre a mano: una barra de más no debe parecer un servidor caído."""
    r = client.get("/api/v1/salud/")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok"}
