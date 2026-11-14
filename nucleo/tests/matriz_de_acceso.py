"""GENERADO por pruebas/permisos/generar_matriz_de_acceso.py desde docs/MATRIZ_TRAZABILIDAD.md §6.1. No editar a mano:
si cambia la Matriz, se regenera, y `--comprobar` falla mientras los dos no coincidan."""

ROLES = ('R-01', 'R-04', 'R-05')

# Acción de §6.1 -> roles que pueden hacerla.
ACCIONES = {
    'Crear una PYME (empresa)': frozenset(['R-05']),
    'Gestionar usuarios de su PYME': frozenset(['R-01']),
    'Registrar máquinas, umbrales y catálogo': frozenset(['R-01']),
    'Registrar un paro': frozenset(['R-01', 'R-04']),
    'Registrar un paro sin conexión (solo Android) [propuesto]': frozenset(['R-04']),
    'Corregir un paro ya cerrado': frozenset(['R-01']),
    'Importar el historial de paros desde un archivo CSV [propuesto]': frozenset(['R-01']),
    'Ver alertas y diagnósticos': frozenset(['R-01', 'R-04']),
    'Aprobar, editar o rechazar un borrador': frozenset(['R-01']),
    'Ver el tablero de indicadores': frozenset(['R-01']),
    'Leer la bitácora de auditoría': frozenset(['R-01']),
    'Ver datos de negocio de cualquier PYME': frozenset([]),
}
