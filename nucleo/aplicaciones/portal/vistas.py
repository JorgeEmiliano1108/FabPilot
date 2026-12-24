"""Portal público del proyecto (ADR 0067). Página estática: sin sesión, sin base de datos y sin guiones."""
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

# Una sola publicación: al sacar un APK nuevo se cambian juntos versión, tamaño, fecha y huella.
APK = {
    "version": "0.1.2",
    "tamano": "62 MB",
    "fecha": "8 de diciembre de 2026",
    "sha256": "5608407d5ae2632bccce398dfddc03277f96d6797617698d2d517cef7f6fae57",
}
POLITICA = "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


@require_safe
def portal(peticion: HttpRequest) -> HttpResponse:
    respuesta = render(peticion, "portal/inicio.html", {"apk": APK})
    respuesta["Content-Security-Policy"] = POLITICA
    return respuesta
