"""Errores del dominio de C-10."""


class ConflictoDeAprobacion(Exception):
    """DT-93: otra aprobación concurrente dejó ya un documento aprobado para esa máquina (índice único parcial)."""
