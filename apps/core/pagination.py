"""Límite común para consultas de colecciones en la API."""

from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """Permite ajustar el tamaño de página hasta cien registros."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
