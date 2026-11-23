"""T-03/T-04/T-05/T-06: endpoints internos de C-03 para los agentes de C-04 (F-5, S9, DT-17). Solo SA-02 con su PYME y alcance
(Matriz §6.2/§6.3). No se publican en el proxy. Las etiquetas `P-<id>` y `B-<id>` derivan del id entero (ADR 0016).
"""
import re
import unicodedata
from datetime import datetime

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.activos.models import Componente, Maquina
from aplicaciones.alertas.models import Repuesto
from aplicaciones.bitacora.registrar import registrar_llamada_de_agente
from aplicaciones.ordenes.casos_de_uso import (
    FueraDeLimite,
    ReferenciaNoEncontrada,
    crear_borrador_desde_agente,
)
from aplicaciones.paros.models import Paro
from nucleo_comun.errores import Conflicto

from .autenticacion import PermisoDeServicio, TokenDeServicio


def _normalizar(texto: str) -> str:
    """Minúsculas sin acentos; los separadores se convierten en espacio (DT-26)."""
    sin_acentos = "".join(c for c in unicodedata.normalize("NFD", str(texto or "").lower()) if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"\w+", sin_acentos))


def _palabras_de_busqueda(texto: str) -> list[str]:
    """Misma semántica que C-04: palabras normalizadas de cuatro letras o más."""
    return list(dict.fromkeys(p for p in _normalizar(texto).split() if len(p) >= 4))


class _VistaDeAgente(APIView):
    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}


class ParosInternosVista(_VistaDeAgente):
    """T-03: historial de paros de una máquina de la PYME del token, desde una fecha (Matriz §6.3)."""

    alcance = "paros:leer"

    @extend_schema(
        parameters=[
            OpenApiParameter("maquina_id", OpenApiTypes.INT, required=True),
            OpenApiParameter("desde", OpenApiTypes.DATETIME, required=True),
        ],
        responses=OpenApiTypes.OBJECT,
    )
    def get(self, request):
        maquina_id = request.query_params.get("maquina_id")
        desde = request.query_params.get("desde")
        try:
            desde = datetime.fromisoformat(desde)
            maquina_id = int(maquina_id)
        except (ValueError, TypeError):
            return Response({"detalle": "maquina_id y desde son obligatorios."}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        if not Maquina.objects.de(request.user.pyme_id).filter(pk=maquina_id).exists():
            return Response({"detalle": "Esa máquina no existe en la PYME."}, status=status.HTTP_404_NOT_FOUND)
        paros = list(Paro.objects.de(request.user.pyme_id).filter(maquina_id=maquina_id, inicio__gte=desde).order_by("inicio"))
        registrar_llamada_de_agente(pyme_id=request.user.pyme_id, cuenta_servicio="SA-02", accion="leer historial de paros",
                         referencia=f"maquina:{maquina_id}")
        return Response([{"id": f"P-{p.pk}", "inicio": p.inicio, "fin": p.fin, "tipo": p.tipo, "causa": p.causa} for p in paros])


class RepuestosInternosVista(_VistaDeAgente):
    """T-04: catálogo de la PYME del token; palabras normalizadas de 4+ letras del texto (DT-26)."""

    alcance = "repuestos:buscar"

    @extend_schema(parameters=[OpenApiParameter("texto", OpenApiTypes.STR)], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        palabras = _palabras_de_busqueda(request.query_params.get("texto") or "")
        catalogo = Repuesto.objects.de(request.user.pyme_id).order_by("id")
        encontrados = [r for r in catalogo if any(p in _normalizar(r.nombre) for p in palabras)]
        registrar_llamada_de_agente(pyme_id=request.user.pyme_id, cuenta_servicio="SA-02", accion="buscar repuestos")
        return Response([{"id": r.pk, "nombre": r.nombre, "precio": str(r.precio)} for r in encontrados])


class PerfilInternoVista(_VistaDeAgente):
    """T-06 (S9): ficha técnica de una máquina de la PYME del token para el diagnóstico.

    Devuelve el número de serie fuera: es un dato de inventario que el modelo nunca necesita (LLM02).
    """

    alcance = "maquinas:leer"

    @extend_schema(parameters=[OpenApiParameter("maquina_id", OpenApiTypes.INT, required=True)],
                   responses=OpenApiTypes.OBJECT)
    def get(self, request):
        try:
            maquina_id = int(request.query_params.get("maquina_id"))
        except (TypeError, ValueError):
            return Response({"detalle": "maquina_id es obligatorio."}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        maquina = Maquina.objects.de(request.user.pyme_id).filter(pk=maquina_id).first()
        if maquina is None:
            return Response({"detalle": "Esa máquina no existe en la PYME."}, status=status.HTTP_404_NOT_FOUND)

        def decimal(valor):
            return None if valor is None else float(valor)

        componentes = Componente.objects.de(request.user.pyme_id).filter(maquina=maquina).order_by("id")
        registrar_llamada_de_agente(pyme_id=request.user.pyme_id, cuenta_servicio="SA-02", accion="leer perfil de máquina",
                                    referencia=f"maquina:{maquina_id}")
        return Response({
            "id": maquina.pk, "nombre": maquina.nombre, "tipo": maquina.tipo,
            "fabricante": maquina.fabricante, "modelo": maquina.modelo,
            "fecha_puesta_en_marcha": maquina.fecha_puesta_en_marcha,
            "horas_de_operacion": decimal(maquina.horas_de_operacion),
            "componentes": [{
                "id": c.pk, "nombre": c.nombre, "marca": c.marca, "modelo": c.modelo,
                "fecha_instalacion": c.fecha_instalacion,
                "horas_al_instalar": decimal(c.horas_al_instalar),
                "vida_util_horas": decimal(c.vida_util_horas),
                "intervalo_mantenimiento_horas": decimal(c.intervalo_mantenimiento_horas),
            } for c in componentes],
        })


class CrearBorradorSerializador(serializers.Serializer):
    alerta_id = serializers.IntegerField()
    repuesto_id = serializers.IntegerField()
    cantidad = serializers.IntegerField(min_value=1)


class BorradoresInternosVista(_VistaDeAgente):
    """T-05: crea un borrador pendiente; nunca aprueba ni envía (P-S06)."""

    alcance = "borradores:crear"

    @extend_schema(request=CrearBorradorSerializador, responses={201: OpenApiTypes.OBJECT})
    def post(self, request):
        forma = CrearBorradorSerializador(data=request.data)
        if not forma.is_valid():
            return Response({"detalle": "El borrador no es válido.", "campos": forma.errors}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        d = forma.validated_data
        try:
            borrador = crear_borrador_desde_agente(
                pyme_id=request.user.pyme_id, alerta_id=d["alerta_id"], repuesto_id=d["repuesto_id"], cantidad=d["cantidad"],
                traza_id=request.data.get("traza_id", ""),
            )
        except ReferenciaNoEncontrada:
            return Response({"detalle": "La alerta o el repuesto no existen en la PYME."}, status=status.HTTP_404_NOT_FOUND)
        except FueraDeLimite:
            return Response({"detalle": "El monto supera el límite de la PYME."}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except Conflicto as e:
            return Response({"detalle": str(e)}, status=status.HTTP_409_CONFLICT)
        return Response({"id": f"B-{borrador.pk}"}, status=status.HTTP_201_CREATED)
