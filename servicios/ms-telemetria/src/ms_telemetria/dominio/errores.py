class ErrorDeDominio(Exception):
    """Base de los errores que el dominio puede explicar."""


class DispositivoDesconocido(ErrorDeDominio):
    """El token no corresponde a ningún dispositivo activo."""


class TokenDeOtroDispositivo(ErrorDeDominio):
    """El token es válido pero pertenece a un dispositivo distinto del declarado (RF-04: 403)."""


class ConsultaNoPermitida(ErrorDeDominio):
    """La consulta pide una ventana o un volumen fuera de lo permitido."""


class LecturaDemasiadoAntigua(ErrorDeDominio):
    """DT-68: la marca de tiempo supera la edad máxima admitida."""


class LecturaEnConflicto(ErrorDeDominio):
    """DT-68: la máquina ya tiene una lectura de ese instante con otros valores."""
