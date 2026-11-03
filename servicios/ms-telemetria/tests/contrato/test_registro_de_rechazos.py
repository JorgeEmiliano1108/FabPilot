"""Contrato de RegistroDeRechazos (TL-2): lo registrado queda disponible para auditoría, en orden."""


def test_registrar_deja_el_rechazo_con_su_dispositivo_y_su_motivo(fabrica):
    fabrica.rechazos().registrar("sim-01", "token de otro dispositivo")
    assert fabrica.rechazos_registrados() == [("sim-01", "token de otro dispositivo")]


def test_admite_un_rechazo_sin_dispositivo_identificado(fabrica):
    fabrica.rechazos().registrar(None, "token de dispositivo desconocido")
    assert fabrica.rechazos_registrados() == [(None, "token de dispositivo desconocido")]


def test_cada_llamada_deja_su_propio_registro_en_orden(fabrica):
    rechazos = fabrica.rechazos()
    rechazos.registrar("sim-01", "primero")
    rechazos.registrar("sim-02", "segundo")
    assert fabrica.rechazos_registrados() == [("sim-01", "primero"), ("sim-02", "segundo")]
