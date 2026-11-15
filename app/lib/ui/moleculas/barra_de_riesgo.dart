import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Puntaje contra umbral (DESIGN.md §5, tarjeta de máquina): «0.82 / umbral 0.70» y una barra con la marca del umbral. El NIVEL lo decide
/// quien llama (regla de nivel por decidir, DU-4): esta molécula no infiere riesgo. El lector oye una sola frase.
class BarraDeRiesgo extends StatelessWidget {
  const BarraDeRiesgo({super.key, required this.puntaje, required this.umbral, required this.nivel});
  final double puntaje, umbral;
  final NivelDeRiesgo nivel;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final p = puntaje.clamp(0.0, 1.0), u = umbral.clamp(0.0, 1.0);
    final textoP = puntaje.toStringAsFixed(2), textoU = umbral.toStringAsFixed(2);
    final esquema = Theme.of(context).colorScheme;
    return Semantics(
      label: t.puntajeSemantica(textoP, textoU),
      excludeSemantics: true,
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
        Text(t.puntajeContraUmbral(textoP, textoU), style: Theme.of(context).textTheme.bodyMedium),
        const SizedBox(height: Tokens.e1),
        LayoutBuilder(builder: (context, limites) {
          final ancho = limites.maxWidth;
          return SizedBox(
            key: const Key('pista'),
            width: ancho,
            height: 12,
            child: Stack(clipBehavior: Clip.none, children: [
              Positioned.fill(
                child: Container(decoration: BoxDecoration(color: esquema.onSurface.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(Tokens.rRadioCampo))),
              ),
              Positioned(
                left: 0, top: 2, bottom: 2,
                child: Container(key: const Key('relleno'), width: ancho * p,
                    decoration: BoxDecoration(color: estiloDeRiesgo(context, nivel).borde, borderRadius: BorderRadius.circular(Tokens.rRadioCampo))),
              ),
              Positioned(left: ancho * u - 1, top: -2, bottom: -2, child: Container(key: const Key('marca-del-umbral'), width: 2, color: esquema.onSurface)),
            ]),
          );
        }),
      ]),
    );
  }
}
