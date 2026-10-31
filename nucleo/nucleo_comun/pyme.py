"""Filtro por PYME obligatorio (RF-02, A01:2025, API1:2023).

Todo modelo con datos de una PYME usa `PymeManager`. Cualquier consulta que se evalúe sin pasar por
`.de(pyme)` lanza `ConsultaSinPyme`: no existe forma silenciosa de olvidar el filtro.
`.sin_filtro_de_pyme()` es la única salida y su uso queda a la vista en el código (migraciones, comandos internos).
"""
from django.db import models


class ConsultaSinPyme(Exception):
    """Se intentó leer o escribir datos de PYME sin indicar a qué PYME pertenecen."""


class PymeQuerySet(models.QuerySet):
    _pyme_fijada = False

    def _clone(self):
        clon = super()._clone()
        clon._pyme_fijada = self._pyme_fijada
        return clon

    def de(self, pyme):
        if pyme is None:
            raise ConsultaSinPyme("La PYME no puede ser None.")
        clon = self.filter(pyme=pyme)
        clon._pyme_fijada = True
        return clon

    def sin_filtro_de_pyme(self):
        clon = self._clone()
        clon._pyme_fijada = True
        return clon

    def _exigir(self):
        if not self._pyme_fijada:
            raise ConsultaSinPyme(f"Consulta de {self.model.__name__} sin filtro por PYME. Usa .de(pyme).")

    def _fetch_all(self):
        self._exigir()
        return super()._fetch_all()

    def count(self):
        self._exigir()
        return super().count()

    def exists(self):
        self._exigir()
        return super().exists()

    def aggregate(self, *args, **kwargs):
        self._exigir()
        return super().aggregate(*args, **kwargs)

    def update(self, **kwargs):
        self._exigir()
        return super().update(**kwargs)

    def delete(self):
        self._exigir()
        return super().delete()


class PymeManager(models.Manager.from_queryset(PymeQuerySet)):
    """`objects` de los modelos por PYME."""
