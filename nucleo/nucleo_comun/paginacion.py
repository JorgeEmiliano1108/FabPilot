"""Paginación del núcleo (DT-64): una sola definición para todas las listas.

`PAGE_SIZE` y `MAX_PAGE_SIZE` se fijan en `settings.REST_FRAMEWORK`; un cliente no puede pedir
más de 100 filas por página. El prefijo `page_size` es el estándar de DRF.
"""
from rest_framework.pagination import PageNumberPagination


class PaginacionDelNucleo(PageNumberPagination):
    page_size_query_param = "page_size"
    max_page_size = 100

    def paginate_queryset(self, queryset, request, view=None):
        # DRF avisa si el queryset no tiene orden: la página 2 podría repetir u omitir filas.
        if hasattr(queryset, "ordered") and not queryset.ordered:
            queryset = queryset.order_by("pk")
        return super().paginate_queryset(queryset, request, view)
