"""DT-04 / RF-01 (A07:2025): los validadores de contraseña de Django están completos. Ninguna vista del núcleo cambia contraseñas todavía
(solo el admin y `createsuperuser` las validan), pero la política debe estar fijada antes de que exista una. Se prueba la política
configurada en AUTH_PASSWORD_VALIDATORS, no cada validador por separado."""
import pytest
from django.contrib.auth.password_validation import CommonPasswordValidator, validate_password
from django.core.exceptions import ValidationError

from aplicaciones.cuentas.models import Usuario


def usuario():
    return Usuario(email="tecnico.lopez@prueba.mx", nombre="Marisol Hernández", rol="R-04")


def comun_largo():
    return next(p for p in sorted(CommonPasswordValidator().passwords) if len(p) >= 12 and p.isalpha())


def rechazada(clave, u=None):
    with pytest.raises(ValidationError) as e:
        validate_password(clave, u)
    return " ".join(e.value.messages)


def test_una_contrasena_fuerte_y_larga_se_acepta():
    validate_password("Caballo-Grapa-Nube-81", usuario())


def test_una_contrasena_de_11_caracteres_se_rechaza_y_una_de_12_no():
    assert "12 caracteres" in rechazada("Abcd-Efgh-9")
    validate_password("Abcd-Efgh-91", usuario())


def test_una_contrasena_solo_numerica_se_rechaza():
    assert "numérica" in rechazada("739204816573") or "numeric" in rechazada("739204816573").lower()


def test_una_contrasena_comun_se_rechaza_aunque_sea_larga():
    clave = comun_largo()
    assert len(clave) >= 12
    rechazada(clave)


@pytest.mark.parametrize("clave", ["tecnico.lopez@prueba.mx1", "marisol-hernandez", "Marisol Hernández 1"])
def test_una_contrasena_muy_parecida_al_correo_o_al_nombre_se_rechaza(clave):   # similitud por semejanza (0,7), no por inclusión
    rechazada(clave, usuario())
