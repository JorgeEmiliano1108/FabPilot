"""Observabilidad mínima del Administrador y del Técnico (ADR 0033): listados por PYME."""
from rest_framework import mixins

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .models import Alerta, Diagnostico
from .serializadores import AlertaSerializador, DiagnosticoSerializador


LECTURA = {Rol.ADMIN, Rol.TECNICO}


class AlertaVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Alerta
    serializer_class = AlertaSerializador
    roles_por_accion = {"list": LECTURA, "retrieve": LECTURA}


class DiagnosticoVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, VistaDePyme):
    modelo = Diagnostico
    serializer_class = DiagnosticoSerializador
    roles_por_accion = {"list": LECTURA, "retrieve": LECTURA}
