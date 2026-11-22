"""Errores que el dominio de C-05 puede explicar (TL-4: los errores de HTTP no cruzan los puertos)."""


class ErrorDeDominio(Exception):
    pass


class ServidorNoDisponible(ErrorDeDominio):
    """Un servicio vecino respondió error o no respondió. `estado` es None si fue fallo de red."""

    def __init__(self, servicio: str, estado: int | None = None):
        self.servicio, self.estado = servicio, estado
        super().__init__(f"{servicio} no disponible ({estado if estado is not None else 'sin respuesta'})")
