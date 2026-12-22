"""Adaptadores de salida en memoria (TL-1, TL-3): mismo contrato que los de PostgreSQL, sin base de datos.

Sirven para desarrollo y pruebas. Cumplen las mismas suites de contrato que los reales (tests/contrato).
"""
from datetime import datetime

from ...dominio.modelos import Dispositivo, Lectura, LecturaEntrante


class RepositorioDispositivosMemoria:
    def __init__(self):
        self._por_hash: dict[str, tuple[Dispositivo, bool]] = {}

    def registrar(self, id: str, pyme_id: int, maquina_id: int, token_hash: str) -> None:
        """Mismo puerto que la ingesta (DT-80): el alta guarda solo el hash, nunca el token."""
        self._por_hash[token_hash] = (Dispositivo(id=id, pyme_id=pyme_id, maquina_id=maquina_id), True)

    def sembrar(self, hash_token: str, disp: Dispositivo, *, activo: bool = True) -> None:
        """Atajo de pruebas y demo: deja un dispositivo ya conocido sin pasar por el caso de uso."""
        self._por_hash[hash_token] = (disp, activo)

    def retirar_de_pyme(self, pyme_id: int) -> list[str]:
        return self._marcar(lambda d, activo: d.pyme_id == pyme_id and activo, False)

    def reactivar(self, pyme_id: int, ids: list[str]) -> list[str]:
        return self._marcar(lambda d, activo: d.pyme_id == pyme_id and d.id in ids and not activo, True)

    def _marcar(self, aplica, activo_nuevo: bool) -> list[str]:
        cambiados = [(h, d) for h, (d, activo) in self._por_hash.items() if aplica(d, activo)]
        for h, d in cambiados:
            self._por_hash[h] = (d, activo_nuevo)
        return sorted(d.id for _, d in cambiados)

    def buscar_por_hash_de_token(self, hash_token: str) -> Dispositivo | None:
        encontrado = self._por_hash.get(hash_token)
        return encontrado[0] if encontrado and encontrado[1] else None


class RepositorioLecturasMemoria:
    def __init__(self):
        self._lecturas: list[Lectura] = []

    def guardar(self, disp: Dispositivo, entrante: LecturaEntrante) -> Lectura:
        # pyme y máquina salen del dispositivo registrado, nunca del cuerpo de la petición.
        for previa in self._lecturas:
            if (previa.pyme_id, previa.maquina_id, previa.marca_de_tiempo) == (disp.pyme_id, disp.maquina_id, entrante.marca_de_tiempo):
                return previa
        lectura = Lectura(id=len(self._lecturas) + 1, dispositivo_id=disp.id, pyme_id=disp.pyme_id, maquina_id=disp.maquina_id,
                          marca_de_tiempo=entrante.marca_de_tiempo, valores=dict(entrante.valores))
        self._lecturas.append(lectura)
        return lectura

    def todas(self) -> list[Lectura]:
        """Lo guardado, en orden de llegada, sin filtros: para que las pruebas afirmen qué se guardó."""
        return list(self._lecturas)

    def listar(self, pyme_id: int, maquina_id: int, desde: datetime, hasta: datetime, limite: int) -> list[Lectura]:
        propias = [x for x in self._lecturas
                   if x.pyme_id == pyme_id and x.maquina_id == maquina_id and desde <= x.marca_de_tiempo < hasta]
        return sorted(propias, key=lambda x: x.marca_de_tiempo, reverse=True)[:limite]

    def ultimas(self, pyme_id: int) -> list[tuple[int, datetime]]:
        por_maquina = {}
        for x in self._lecturas:
            if x.pyme_id == pyme_id and (x.maquina_id not in por_maquina or x.marca_de_tiempo > por_maquina[x.maquina_id]):
                por_maquina[x.maquina_id] = x.marca_de_tiempo
        return sorted(por_maquina.items())


class RegistroDeRechazosMemoria:
    """DT-58: agrega por clave/motivo; el conteo crece en vez de crecer una fila por ataque."""

    def __init__(self):
        self.registros: list[tuple[str | None, str, int]] = []

    def calidad(self, pyme_id, desde, hasta):
        """Sin dispositivos ni Lecturas en memoria no hay a quién atribuir la calidad: lista vacía."""
        return []

    def registrar(self, dispositivo_id: str | None, motivo: str) -> None:
        clave = dispositivo_id or "desconocido"
        for i, (c, m, n) in enumerate(self.registros):
            if c == clave and m == motivo:
                self.registros[i] = (c, m, n + 1)
                return
        self.registros.append((clave, motivo, 1))
