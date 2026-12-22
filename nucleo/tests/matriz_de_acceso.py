"""GENERADO por pruebas/permisos/generar_matriz_de_acceso.py desde docs/MATRIZ_TRAZABILIDAD.md §6.1. No editar a mano:
si cambia la Matriz, se regenera, y `--comprobar` falla mientras los dos no coincidan."""

ROLES = ('R-01', 'R-04', 'R-05')

# Acción de §6.1 -> roles que pueden hacerla.
ACCIONES = {
    'Crear una PYME (empresa)': frozenset(['R-05']),
    'Gestionar usuarios de su PYME': frozenset(['R-01']),
    'Registrar máquinas y umbrales por API (RF-03, ADR 0038)': frozenset(['R-01']),
    'Registrar catálogo (componentes y repuestos)': frozenset(['R-01']),
    'Registrar un paro': frozenset(['R-01', 'R-04']),
    'Registrar un paro sin conexión (solo Android) [propuesto]': frozenset(['R-04']),
    'Corregir un paro ya cerrado': frozenset(['R-01']),
    'Importar el historial de paros desde un archivo CSV [propuesto]': frozenset(['R-01']),
    'Ver alertas y diagnósticos': frozenset(['R-01', 'R-04']),
    'Ver notificaciones y mantenimiento sugerido (RF-12/RF-19)': frozenset(['R-01', 'R-04']),
    'Marcar notificación como leída': frozenset(['R-01', 'R-04']),
    'Aprobar, editar o rechazar un borrador': frozenset(['R-01']),
    'Ver el tablero de indicadores': frozenset(['R-01']),
    'Ver la cola Hoy (priorización del Administrador)': frozenset(['R-01']),
    'Leer la bitácora de auditoría': frozenset(['R-01']),
    'Escribir bitácora técnica por máquina (RF-20)': frozenset(['R-01', 'R-04']),
    'Consultar historial de una máquina (RF-21)': frozenset(['R-01', 'R-04']),
    'Generar y descargar informe técnico (RF-22)': frozenset(['R-01', 'R-04']),
    'Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23)': frozenset(['R-01']),
    'Ver el panel de componentes por PYME': frozenset(['R-01', 'R-04']),
    'Ver datos de negocio de cualquier PYME': frozenset([]),
    'Ver el panel operativo de la aplicación': frozenset(['R-05']),
    'Crear usuarios y PYMES de la plataforma': frozenset(['R-05']),
    'Registrar máquinas de cualquier PYME (alta del Vigilante)': frozenset(['R-05']),
    'Leer la bitácora de la plataforma': frozenset(['R-05']),
    'Ver la interfaz del técnico en modo solo lectura': frozenset(['R-05']),
    'Enviar una recomendación al Buzón (RF-35)': frozenset(['R-01', 'R-04']),
    'Leer el Buzón de recomendaciones de todas las PYMES (RF-35, ADR 0064)': frozenset(['R-05']),
}
