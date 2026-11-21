"""Escritor único de la bitácora (S-04, RF-11, DT-49).

Profundiza el registro de auditoría: quien escribe no arma una `Entrada` ni decide el tipo de actor. Entrega la acción,
el actor y el objeto afectado; el módulo valida que los campos sean códigos de dominio (no texto libre ni PII), deduce el
tipo de actor y toma el `request_id` del contexto de correlación (S3) si no se le pasa uno.

La entrada se escribe dentro de la transacción del cambio. Este módulo no abre una transacción propia: si el caso de uso
falla después de registrar, la entrada desaparece con el resto (RF-11, DT-37).
"""
import re

from nucleo_comun.observabilidad import actual

from .models import Entrada

# Códigos de dominio en español, sin mayúsculas, saltos, correos ni puntuación libre.
PATRON_ACCION = re.compile(r"^[a-záéíóúüñ][a-z0-9áéíóúüñ _().:-]{0,119}$")
PATRON_REFERENCIA = re.compile(r"^[a-z][a-z0-9_]*:[A-Za-z0-9_.:-]{1,57}$")
PATRON_TRAZA = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
PATRON_CUENTA = re.compile(r"^SA-\d{2}$")
PATRON_REQUEST = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def registrar_evento(*, pyme, accion, usuario=None, cuenta_servicio="", referencia="", traza_id="", request_id=None) -> Entrada:
    """Registra una acción humana (`usuario`) o de agente (`cuenta_servicio`), nunca las dos.

    `accion` es un verbo de dominio (`aprobar borrador`, `importar historial de paros (2)`); `referencia` identifica el
    objeto con `tipo:id` (`borrador:7`, `importacion:<huella>`). `request_id` se toma del contexto de la petición si no
    se indica. Una cuenta de servicio debe traer su `traza_id` (RF-11).
    """
    tiene_usuario = usuario is not None
    tiene_cuenta = bool(cuenta_servicio)
    if tiene_usuario == tiene_cuenta:
        raise ValueError("La bitácora exige exactamente un actor: usuario o cuenta de servicio.")
    if tiene_usuario and usuario.pk is None:
        raise ValueError("El usuario de la bitácora debe estar guardado.")
    if tiene_cuenta and not PATRON_CUENTA.fullmatch(cuenta_servicio):
        raise ValueError(f"La cuenta de servicio debe tener el formato SA-02: {cuenta_servicio!r}.")
    if tiene_cuenta and not traza_id:
        # RF-11: la traza de LangSmith viaja como X-Request-ID y el middleware la pone en el contexto (S3).
        traza_id = actual() or ""
    if tiene_cuenta and not traza_id:
        raise ValueError("Una acción de agente exige traza_id (RF-11).")

    if not isinstance(accion, str) or not PATRON_ACCION.fullmatch(accion):
        raise ValueError(f"La acción no es un código de dominio válido: {accion!r}.")
    if referencia and (len(referencia) > 64 or not PATRON_REFERENCIA.fullmatch(referencia)):
        raise ValueError(f"La referencia debe ser tipo:id y no llevar PII: {referencia!r}.")
    if traza_id and not PATRON_TRAZA.fullmatch(traza_id):
        raise ValueError(f"La traza no tiene un formato válido: {traza_id!r}.")
    identificador = actual() if request_id is None else request_id
    if identificador and not PATRON_REQUEST.fullmatch(identificador):
        raise ValueError(f"El request_id no tiene un formato válido: {identificador!r}.")

    return Entrada.objects.create(
        pyme=pyme,
        actor_tipo=Entrada.ActorTipo.AGENTE if tiene_cuenta else Entrada.ActorTipo.PERSONA,
        usuario=usuario,
        cuenta_servicio=cuenta_servicio,
        accion=accion,
        traza_id=traza_id,
        referencia=referencia,
        request_id=identificador or "",
    )


def registrar_llamada_de_agente(*, pyme_id, cuenta_servicio, accion, referencia="", traza_id="") -> Entrada:
    """T-01 a T-05 (RF-11): una entrada por llamada de un agente, con la PYME del token y la traza del contexto.

    Delgada sobre `registrar_evento`: resuelve la PYME y deja que el escritor tome `actual()` como traza si no se le pasa.
    """
    from aplicaciones.pymes.models import Pyme

    return registrar_evento(
        pyme=Pyme.objects.get(pk=pyme_id), cuenta_servicio=cuenta_servicio, accion=accion,
        referencia=referencia, traza_id=traza_id,
    )
