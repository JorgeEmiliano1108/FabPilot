import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';

enum TipoDeBanner { informativo, advertencia }

/// Banner (DESIGN.md §5): franja bajo la barra superior para «Sin conexión» o «Datos desactualizados». Región viva: se anuncia al aparecer.
class BannerDeEstado extends StatelessWidget {
  const BannerDeEstado({super.key, required this.tipo, required this.mensaje});
  final TipoDeBanner tipo;
  final String mensaje;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    final (fondo, texto, icono) = switch (tipo) {
      TipoDeBanner.informativo => (esquema.primaryContainer, esquema.onPrimaryContainer, Icons.cloud_off),
      TipoDeBanner.advertencia => (esquema.surfaceContainerLowest, esquema.error, Icons.warning_amber_rounded),
    };
    return Semantics(
      container: true,
      liveRegion: true,
      child: Container(
        width: double.infinity,
        decoration: BoxDecoration(color: fondo, border: tipo == TipoDeBanner.advertencia ? Border.all(color: esquema.error) : null),
        padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral, vertical: Tokens.e3),
        child: Row(children: [
          Icon(icono, color: texto),
          const SizedBox(width: Tokens.e3),
          Expanded(child: Text(mensaje, style: TextStyle(color: texto))),
        ]),
      ),
    );
  }
}
