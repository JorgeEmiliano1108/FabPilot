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


class RespuestaDeModeloInvalida(ErrorDeDominio):
    """El proveedor devolvió una respuesta que no puede validarse como salida estructurada (LLM05, API10)."""


class ServidorNoDisponible(ErrorDeDominio):
    """Un servicio vecino respondió error o no respondió (TL-4: HTTP no cruza el puerto)."""

    def __init__(self, servicio: str, estado: int | None = None):
        self.servicio, self.estado = servicio, estado
        super().__init__(f"{servicio} no disponible ({estado if estado is not None else 'sin respuesta'})")


class AgentesDesactivados(ErrorDeDominio):
    """DT-44: el interruptor de emergencia está activo; no se ejecuta ningún grafo."""
