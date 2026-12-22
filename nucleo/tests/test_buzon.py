"""RF-35: Buzón de recomendaciones. Escriben R-01 y R-04; solo el administrador de la aplicación (R-05) lee (P-U17, P-S21)."""
import pytest

from nucleo_comun.roles import Rol

ENVIAR, LEER = "/api/v1/recomendaciones/", "/api/observacion/v1/recomendaciones/"


@pytest.fixture
def tecnico(crear_usuario, pyme_a, cliente_de):
    return cliente_de(crear_usuario(Rol.TECNICO, pyme_a))


@pytest.fixture
def vigilante(crear_usuario, cliente_de):
    return cliente_de(crear_usuario(Rol.OPERADOR_PLATAFORMA, None))


def enviar(cliente, texto, **extra):
    return cliente.post(ENVIAR, {"texto": texto, **extra}, format="json")


@pytest.mark.parametrize("rol", [Rol.ADMIN, Rol.TECNICO])
def test_quien_usa_la_app_envia_y_el_administrador_de_la_aplicacion_lo_lee(crear_usuario, pyme_a, cliente_de, vigilante, rol):
    r = enviar(cliente_de(crear_usuario(rol, pyme_a)), "Quisiera exportar el Historial a Excel.")
    assert r.status_code == 201, r.content

    [fila] = vigilante.get(LEER).json()["results"]
    assert fila["texto"] == "Quisiera exportar el Historial a Excel."
    assert (fila["pyme"], fila["rol"]) == (pyme_a.nombre, rol)
    assert set(fila) == {"id", "texto", "pyme", "rol", "creado"}  # sin nombre ni correo de la persona


def test_la_pyme_sale_de_la_sesion_y_no_del_cuerpo(tecnico, vigilante, pyme_a, pyme_b):
    assert enviar(tecnico, "Letra más grande en planta.", pyme=pyme_b.pk).status_code == 201
    assert vigilante.get(LEER).json()["results"][0]["pyme"] == pyme_a.nombre


def test_la_mas_reciente_va_primero_y_la_lista_se_pagina(tecnico, vigilante):
    for n in range(3):
        assert enviar(tecnico, f"Idea {n}").status_code == 201
    cuerpo = vigilante.get(LEER + "?page_size=2").json()
    assert cuerpo["count"] == 3 and [f["texto"] for f in cuerpo["results"]] == ["Idea 2", "Idea 1"]


def test_no_guarda_correos_telefonos_ni_secretos(tecnico, vigilante):
    enviar(tecnico, "Avísenme a ana.ruiz@taller.mx o al 442 123 4567, clave abcdefghijklmnopqrstuvwxyz0123456789.")
    texto = vigilante.get(LEER).json()["results"][0]["texto"]
    assert "ana.ruiz" not in texto and "4567" not in texto and "abcdefghij" not in texto
    assert texto.startswith("Avísenme a [correo]")


def test_no_altera_los_nombres_de_pantallas(tecnico, vigilante):
    """El enmascarado del feedback toma dos palabras con mayúscula por un nombre: aquí dañaría la recomendación."""
    enviar(tecnico, "El Modo Básico no explica nada.")
    assert vigilante.get(LEER).json()["results"][0]["texto"] == "El Modo Básico no explica nada."


@pytest.mark.parametrize("texto", ["", "   ", "x" * 1001])
def test_rechaza_un_mensaje_vacio_o_demasiado_largo(tecnico, texto):
    assert enviar(tecnico, texto).status_code == 400


def test_limita_los_envios_por_persona(tecnico, crear_usuario, pyme_a, cliente_de):
    codigos = [enviar(tecnico, f"Idea {n}").status_code for n in range(11)]
    assert codigos == [201] * 10 + [429]
    otra = cliente_de(crear_usuario(Rol.ADMIN, pyme_a))
    assert enviar(otra, "Otra persona sí puede.").status_code == 201


def test_quien_escribe_no_lee_y_quien_lee_no_escribe(tecnico, vigilante, crear_usuario, pyme_a, cliente_de):
    assert tecnico.get(LEER).status_code == 403
    assert cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).get(LEER).status_code == 403
    assert enviar(vigilante, "No soy de ninguna empresa.").status_code == 403


def test_leer_el_buzon_queda_en_la_bitacora_de_plataforma(vigilante):
    from aplicaciones.observacion.models import EntradaDePlataforma

    vigilante.get(LEER)
    assert EntradaDePlataforma.objects.filter(accion="consultar buzón").count() == 1
