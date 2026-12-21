"""Filtro por PYME obligatorio (RF-02, A01:2025, API1:2023).

Todo modelo con datos de una PYME usa `PymeManager`. Cualquier consulta que se evalúe sin pasar por
`.de(pyme)` lanza `ConsultaSinPyme`: no existe forma silenciosa de olvidar el filtro.
`.sin_filtro_de_pyme()` es la única salida y su uso queda a la vista en el código (migraciones, comandos internos).
"""
from __future__ import annotations

from typing import Any, Self, TypeVar, cast

from django.db import models

_M = TypeVar("_M", bound=models.Model, covariant=True)


class ConsultaSinPyme(Exception):
    """Se intentó leer o escribir datos de PYME sin indicar a qué PYME pertenecen."""


class PymeQuerySet(models.QuerySet[_M]):
    _pyme_fijada = False

    # `_clone` y `_fetch_all` son API privada de Django: el único punto donde el filtro se propaga y se hace cumplir.
    def _clone(self) -> Self:
        clon = super()._clone()  # type: ignore[misc]
        clon._pyme_fijada = self._pyme_fijada
        return clon  # type: ignore[no-any-return]

    def de(self, pyme: Any) -> Self:
        if pyme is None:
            raise ConsultaSinPyme("La PYME no puede ser None.")
        clon = self.filter(pyme=pyme)
        clon._pyme_fijada = True
        return clon

    def sin_filtro_de_pyme(self) -> Self:
        clon = self._clone()
        clon._pyme_fijada = True
        return clon

    def _exigir(self) -> None:
        if not self._pyme_fijada:
            raise ConsultaSinPyme(f"Consulta de {self.model.__name__} sin filtro por PYME. Usa .de(pyme).")

    def _fetch_all(self) -> None:
        self._exigir()
        super()._fetch_all()

    def count(self) -> int:
        self._exigir()
        return super().count()

    def exists(self) -> bool:
        self._exigir()
        return super().exists()

    def aggregate(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        self._exigir()
        return super().aggregate(*args, **kwargs)

    def update(self, **kwargs: Any) -> int:
        self._exigir()
        return super().update(**kwargs)

    def delete(self) -> tuple[int, dict[str, int]]:
        self._exigir()
        return super().delete()


class PymeManager(models.Manager[_M]):
    """`objects` de los modelos por PYME. Genérico sobre el modelo: `Maquina.objects.de(pyme)` conserva su tipo.

    Los métodos de consulta (`filter`, `count`, …) los reenvía `Manager` al queryset, por eso basta con apuntar `_queryset_class` y declarar
    aquí los dos métodos públicos propios del queryset (el `from_queryset` dinámico que había antes no se puede tipar).
    """

    _queryset_class = PymeQuerySet

    def get_queryset(self) -> PymeQuerySet[_M]:
        return cast(PymeQuerySet[_M], super().get_queryset())  # `_queryset_class` hace que sea un PymeQuerySet

    def de(self, pyme: Any) -> PymeQuerySet[_M]:
        return self.get_queryset().de(pyme)

    def sin_filtro_de_pyme(self) -> PymeQuerySet[_M]:
        return self.get_queryset().sin_filtro_de_pyme()
