"""A02:2025 — HSTS también en el despliegue sin Nginx (Render). La cabecera la emite Django cuando el proxy dice HTTPS."""
from django.test import Client


def test_una_respuesta_sobre_https_lleva_hsts():
    respuesta = Client().get("/api/v1/salud/", HTTP_X_FORWARDED_PROTO="https")
    assert respuesta.headers["Strict-Transport-Security"] == "max-age=31536000; includeSubDomains"


def test_una_respuesta_sobre_http_no_lleva_hsts():
    assert "Strict-Transport-Security" not in Client().get("/api/v1/salud/")
