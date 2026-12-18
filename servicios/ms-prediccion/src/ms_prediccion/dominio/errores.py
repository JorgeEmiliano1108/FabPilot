class ServicioExternoRechazo(Exception):
    """Otro servicio respondió con un estado de error (DT-27, TL-4). Los adaptadores traducen aquí `httpx.HTTPStatusError`:
    el dominio no conoce la tecnología. Solo guarda el estado; nunca el cuerpo, la URL ni las cabeceras."""

    def __init__(self, estado: int):
        super().__init__(f"El servicio respondió {estado}")
        self.estado = estado
