class SinEvidencia(Exception):
    """El modelo no sostiene una causa con datos citados: es un resultado válido (RF-07), no un fallo."""


class ErrorDeDominio(Exception):
    pass


class LimiteExcedido(ErrorDeDominio):
    """Se llegó a un tope de RNF-07; la ejecución termina como «incompleto»."""

    def __init__(self, motivo: str):
        super().__init__(motivo)
        self.motivo = motivo


class HerramientaNoPermitida(ErrorDeDominio):
    """El agente intentó usar una herramienta que no es suya (Matriz §2.2, LLM06)."""


class ConsultaFueraDeLimites(ErrorDeDominio):
    """La herramienta recibió una ventana o un valor fuera de lo permitido (Matriz §6.3)."""


class BorradorYaCreado(ErrorDeDominio):
    """T-05: un borrador por alerta."""


class CitaInventada(ErrorDeDominio):
    """El modelo citó un ID que no salió de las herramientas (LLM09, RF-07)."""


class MontoExcedeLimite(ErrorDeDominio):
    """C-03 no creó el borrador porque el monto supera el límite de la PYME (RF-08): se avisa, no se crea."""


class PropuestaInvalida(ErrorDeDominio):
    """El modelo propuso un repuesto que no está entre los candidatos del catálogo (LLM05)."""


class ServicioExternoRechazo(ErrorDeDominio):
    """Otro servicio respondió con un estado de error (DT-27, TL-4). Los adaptadores traducen aquí `httpx.HTTPStatusError`:
    el dominio no conoce la tecnología. Solo guarda el estado; nunca el cuerpo, la URL ni las cabeceras."""

    def __init__(self, estado: int):
        super().__init__(f"El servicio respondió {estado}")
        self.estado = estado
