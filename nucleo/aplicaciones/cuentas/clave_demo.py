"""La única puerta por la que `DEMO_CLAVE` llega a la base (ADR 0068).

Sirve para crear las cuentas de la demo; a partir de ahí manda la base y un arranque no la toca. Para recuperar el
acceso (Render Free no tiene consola) se pone `DEMO_RESTABLECER_CLAVE=true`, se despliega y se quita.
"""
from nucleo_comun.entorno import leer_bool

from .models import Usuario
from .sesiones import cortar_sesiones

VARIABLE_DE_RECUPERACION = "DEMO_RESTABLECER_CLAVE"


def aplicar_clave_demo(usuario: Usuario, clave: str) -> None:
    recuperar = bool(usuario.password) and leer_bool(VARIABLE_DE_RECUPERACION)
    if usuario.password and not recuperar:
        return
    usuario.set_password(clave)
    usuario.is_active = True
    usuario.save(update_fields=["password", "is_active"])
    if recuperar:
        cortar_sesiones(usuario)


# Cuentas compartidas entre quienes prueban la demo: no se les exige ni se les permite cambiar la clave.
CORREOS_DEMO = ("tecnico@demo.fabpilot.mx", "admin@demo.fabpilot.mx")
