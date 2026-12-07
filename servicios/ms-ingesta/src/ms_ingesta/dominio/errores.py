"""Errores de la ingesta. `codigo` viaja al worker de C-03 sin exponer la página."""


class IngestaError(Exception):
    codigo = "ingesta_fallida"


class FuenteNoPermitida(IngestaError):
    def __init__(self, codigo: str):
        super().__init__(codigo)
        self.codigo = codigo


class ContenidoNoUtilizable(IngestaError):
    def __init__(self, codigo: str):
        super().__init__(codigo)
        self.codigo = codigo
