"""Portal público del proyecto (ADR 0067). Página estática: sin sesión, sin base de datos y sin guiones."""
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

# Una sola publicación: al sacar un APK nuevo se cambian juntos versión, tamaño, fecha y huella.
APK = {
    "version": "0.1.4",
    "tamano": "63 MB",
    "fecha": "26 de diciembre de 2026",
    "sha256": "89aa141eac5a7ed2dee4f72c1b7f5ab9b5199c8ea079f98a0dc83d463958c7e5",
}
POLITICA = "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


@require_safe
def portal(peticion: HttpRequest) -> HttpResponse:
    respuesta = render(peticion, "portal/inicio.html", {"apk": APK})
    respuesta["Content-Security-Policy"] = POLITICA
    return respuesta
