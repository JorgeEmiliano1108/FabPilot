import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/estados/estado_de_pantalla.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';
import '../moleculas/moleculas.dart';

/// Los cinco casos de `EstadoDePantalla`, pintados igual en toda la app (DESIGN.md §7). Lo usan las plantillas; las páginas no lo llaman.
class CuerpoSegunEstado<T> extends StatelessWidget {
  const CuerpoSegunEstado({
    super.key,
    required this.estado,
    required this.constructor,
    required this.mensajeVacio,
    required this.iconoVacio,
    this.alReintentar,
    this.bloquesEsqueleto = 3,
  });
  final EstadoDePantalla<T> estado;
  final Widget Function(T datos) constructor;
  final String mensajeVacio;
  final IconData iconoVacio;
  final VoidCallback? alReintentar;
  final int bloquesEsqueleto;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return switch (estado) {
      Cargando() => Semantics(
          container: true,
          liveRegion: true,
          label: t.estadoCargando,
          child: Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(children: [
              for (var i = 0; i < bloquesEsqueleto; i++)
                const Padding(padding: EdgeInsets.only(bottom: Tokens.e3), child: BloqueEsqueleto(alto: 96)),
            ]),
          ),
        ),
      Vacio() => EstadoVacio(icono: iconoVacio, mensaje: mensajeVacio, accion: alReintentar == null ? null : t.estadoVacioAccion, alAccionar: alReintentar),
      ErrorDePantalla(:final mensaje, :final reintentable) => Semantics(
          liveRegion: true,
          child: EstadoVacio(icono: Icons.error_outline, mensaje: mensaje, accion: reintentable && alReintentar != null ? t.reintentar : null, alAccionar: alReintentar),
        ),
      ConDatos(:final datos) => constructor(datos),
      SinConexion(:final guardados) => Column(mainAxisSize: MainAxisSize.min, children: [
          BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: t.bannerSinConexion),
          if (guardados != null) constructor(guardados) else EstadoVacio(icono: Icons.cloud_off, mensaje: t.sinDatosGuardados),
        ]),
    };
  }
}
