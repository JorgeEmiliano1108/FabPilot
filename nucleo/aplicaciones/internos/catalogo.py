"""Costura de consulta de las herramientas de C-04: paros, repuestos, fichas, personas y máquinas de la PYME del token.
"""
from datetime import datetime

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.activos.models import Maquina
from aplicaciones.componentes.models import Componente, FichaDeModelo
from aplicaciones.componentes.models import Repuesto
from aplicaciones.paros.models import Paro
from aplicaciones.cuentas.models import Usuario

from .autenticacion import PermisoDeServicio, TokenDeServicio
from .comun import SolicitudInvalida, pyme_de


class HistorialParosVista(APIView):
    """T-03 para AG-03: solo el historial de la Máquina de la Alerta, de la PYME del token."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "paros:leer"

    @extend_schema(
        parameters=[OpenApiParameter("maquina_id", int, required=True, description="La Máquina de la Alerta; debe ser de la PYME del token."),
                    OpenApiParameter("desde", str, description="Fecha ISO 8601: solo Paros que empiezan desde entonces."),
                    OpenApiParameter("limite", int, description="Máximo de Paros (por defecto 100).")],
        responses={200: None, 404: None, 422: None}, summary="Historial de Paros (T-03)")
    def get(self, request: Request) -> Response:
        pyme_id = pyme_de(request)
        try:
            maquina_id = int(request.query_params.get("maquina_id", ""))
        except (TypeError, ValueError):
            raise SolicitudInvalida("Falta maquina_id.") from None
        # La máquina ajena no existe para quien llama: 404, no una lista vacía que revele su existencia.
        get_object_or_404(Maquina.objects.de(pyme_id), pk=maquina_id)

        desde = request.query_params.get("desde")
        if desde:
            try:
                datetime.fromisoformat(desde.replace("Z", "+00:00"))
            except ValueError:
                raise SolicitudInvalida("`desde` no es una fecha válida.") from None
        try:
            limite = int(request.query_params.get("limite", 100))
        except ValueError:
            raise SolicitudInvalida("`limite` no es entero.") from None
        if not 1 <= limite <= 100:
            raise SolicitudInvalida("`limite` debe estar entre 1 y 100.")

        consulta = Paro.analizables(pyme_id).filter(maquina_id=maquina_id)
        if desde:
            consulta = consulta.filter(inicio__gte=desde)
        paros = consulta.order_by("-inicio")[:limite]
        return Response({"paros": [{
            "id": f"P-{p.pk}", "inicio": p.inicio.isoformat(), "fin": p.fin.isoformat() if p.fin else None,
            "tipo": p.tipo, "causa": p.causa,
        } for p in paros]})


class CatalogoRepuestosVista(APIView):
    """T-04 para AG-04: solo el catálogo de Repuestos de la PYME del token."""

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "catalogo:leer"

    @extend_schema(
        parameters=[OpenApiParameter("texto", str, description="Causa probable en frase; se buscan sus palabras de 4 letras o más (máx. 80 caracteres).")],
        responses={200: None}, summary="Buscar Repuestos del catálogo (T-04)")
    def get(self, request: Request) -> Response:
        # El grafo envía la causa probable como frase; T-04 debe encontrar palabras del nombre.
        palabras = [p for p in request.query_params.get("texto", "")[:80].split() if len(p) >= 4]
        consulta = Repuesto.objects.de(pyme_de(request)).filter(activo=True)
        if palabras:
            filtro = Q()
            for palabra in palabras:
                filtro |= Q(nombre__icontains=palabra)
            consulta = consulta.filter(filtro)
        repuestos = consulta.order_by("nombre")[:50]
        return Response({"repuestos": [
            {"id": r.pk, "nombre": r.nombre, "precio": str(r.precio), "aprobado": r.aprobado}
            for r in repuestos
        ]})


class BuscadorFichasVista(APIView):
    """T-06 (ADR 0030): ficha de la Máquina, con componentes aprobados por R-01.

    Solo se devuelven componentes con `aprobado=True`: una ficha sin aprobación
    humana no puede entrar al Diagnóstico. Sin coincidencia, 404 (no se inventa ficha).
    """

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "fichas:leer"

    @extend_schema(responses={200: None, 404: None}, summary="Buscar ficha técnica por marca y modelo (T-06)")
    def get(self, request: Request) -> Response:
        marca = request.query_params.get("marca", "")[:80]
        modelo = request.query_params.get("modelo", "")[:80]
        maquina = Maquina.objects.de(pyme_de(request)).filter(marca__icontains=marca, modelo__icontains=modelo).first()
        if maquina is None:
            raise NotFound("No hay ficha aprobada para esa marca y modelo.")
        pyme = pyme_de(request)
        ficha = (FichaDeModelo.objects.de(pyme)
                 .filter(marca__iexact=maquina.marca, modelo__iexact=maquina.modelo,
                         aprobado=True, activo=True)
                 .order_by("-fecha_verificacion", "-pk")
                 .first())
        componentes = Componente.objects.de(pyme).filter(aprobado=True, activo=True).order_by("nombre")
        return Response({
            "marca": maquina.marca, "modelo": maquina.modelo,
            "numero_serie": "",  # RNF-06: nunca sale del núcleo hacia el Asistente de IA
            "ficha_id": ficha.pk if ficha else None,
            "uso_previsto": ficha.uso_previsto if ficha else "",
            "mantenimiento": ficha.mantenimiento if ficha else [],
            "markdown": ficha.markdown if ficha else "",
            "componentes": [{"id": c.pk, "nombre": c.nombre, "tipo": c.tipo} for c in componentes],
            "fuentes": [{"fuente": c.fuente, "url_oficial": c.url_oficial,
                         "fecha_verificacion": c.fecha_verificacion.isoformat() if c.fecha_verificacion else None}
                        for c in componentes]
                       + ([{"fuente": ficha.fuente, "url_oficial": ficha.url_oficial,
                            "fecha_verificacion": ficha.fecha_verificacion.isoformat() if ficha.fecha_verificacion else None}]
                          if ficha else []),
        })


class PersonasDeLaPymeVista(APIView):
    """RNF-06: los nombres de la PYME del token, para enmascararlos antes de enviar datos al Asistente.

    Solo SA-02 con alcance `personas:leer`. Nunca devuelve correos ni datos de otra PYME.
    """

    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-02"}
    alcance = "personas:leer"

    @extend_schema(responses={200: None}, summary="Nombres de la PYME para enmascarar (RNF-06)")
    def get(self, request: Request) -> Response:
        nombres = (Usuario.objects
                   .filter(pyme_id=pyme_de(request), is_active=True)
                   .exclude(nombre="")
                   .values_list("nombre", flat=True)
                   .order_by("nombre")[:200])
        return Response({"nombres": sorted(set(nombres))})


class MaquinasInternasVista(APIView):
    """ADR 0014/0055: SA-03 enumera máquinas y umbrales para alimentar el lote de C-05.

    Es una vista de plataforma: el `pyme` del token identifica a la cuenta de servicio, no
    filtra las máquinas. Solo existe en la API interna; C-02 devuelve 404 para `/api/interno/`.
    El filtro de PYME se levanta de forma explícita con `sin_filtro_de_pyme()` y el ámbito
    `maquinas:leer:todas` nunca se entrega a un usuario.
    """
    authentication_classes = [TokenDeServicio]
    permission_classes = [PermisoDeServicio]
    cuentas_permitidas = {"SA-03"}
    alcance = "maquinas:leer:todas"

    @extend_schema(responses={200: None}, summary="Máquinas y umbrales para el lote (solo SA-03)")
    def get(self, request: Request) -> Response:
        maquinas = (Maquina.objects.sin_filtro_de_pyme()
                    .filter(pyme__aislada_desde__isnull=True)   # DT-42
                    .order_by("pyme_id", "pk")
                    .values("pyme_id", "id", "umbral")[:1000])
        return Response({"maquinas": [
            {"pyme_id": m["pyme_id"], "maquina_id": m["id"], "umbral": float(m["umbral"])}
            for m in maquinas
        ]})
