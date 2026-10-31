from ...dominio.modelos import LecturaResumen, PuntajeDeRiesgo


class ModeloPlaceholder:
    """[Supuesto] El entrenamiento del modelo está fuera del alcance del esqueleto (ML clásico llega con HU-05).
    Sin lecturas devuelve 0.0: sin datos no hay alerta."""

    def puntuar(self, lecturas: list[LecturaResumen]) -> float:
        return 0.0


class AlmacenEnMemoria:
    """[Supuesto] C-05 no tiene base de datos en la Matriz (§6.4); el último puntaje vive en memoria. Se pierde al reiniciar
    (brecha B-nueva: dónde persistir «actualizado hace X min», RF-06)."""

    def __init__(self):
        self._datos: dict[tuple[int, int], PuntajeDeRiesgo] = {}

    def guardar(self, puntaje: PuntajeDeRiesgo) -> None:
        self._datos[(puntaje.pyme_id, puntaje.maquina_id)] = puntaje

    def obtener(self, pyme_id: int, maquina_id: int) -> PuntajeDeRiesgo | None:
        return self._datos.get((pyme_id, maquina_id))
