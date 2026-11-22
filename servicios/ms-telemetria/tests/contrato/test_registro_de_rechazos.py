"""Contrato de RegistroDeRechazos (TL-2, DT-58): rechazos agregados por clave/motivo/ventana."""


def _filas(fabrica, motivo):
    return [f for f in fabrica.rechazos_registrados() if f[1] == motivo]


def test_registrar_deja_el_rechazo_con_su_clave_y_motivo(fabrica):
    motivo = "token de otro dispositivo [unic]"
    fabrica.rechazos().registrar("sim-01", motivo)
    assert ("sim-01", motivo, 1) in _filas(fabrica, motivo)


def test_admite_un_rechazo_sin_dispositivo_identificado(fabrica):
    motivo = "token de dispositivo desconocido [unic]"
    fabrica.rechazos().registrar(None, motivo)
    assert ("desconocido", motivo, 1) in _filas(fabrica, motivo)


def test_una_ventana_con_varios_ataques_no_llena_la_tabla(fabrica):
    """DT-58: 10 tokens malos seguidos -> UNA fila con conteo 10, no 10 filas."""
    motivo = "ataque-10-intentos-unic"
    rechazos = fabrica.rechazos()
    for _ in range(10):
        rechazos.registrar(None, motivo)
    filas = _filas(fabrica, motivo)
    assert len(filas) == 1 and filas[0][2] == 10
