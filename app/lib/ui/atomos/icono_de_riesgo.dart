import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

enum NivelDeRiesgo { bajo, medio, alto, sinDato }

/// Traduce el valor del contrato (`nivel_de_riesgo`) al enum de la UI. Un valor no reconocido nunca se inventa como «Bajo»:
/// se muestra «Sin dato» con tono neutro (ADR-0041; DESIGN §6). El valor desconocido nunca se presenta como riesgo bajo.
NivelDeRiesgo nivelDeRiesgoDesde(String valor) => switch (valor) {
      'medio' => NivelDeRiesgo.medio,
      'alto' => NivelDeRiesgo.alto,
      'bajo' => NivelDeRiesgo.bajo,
      _ => NivelDeRiesgo.sinDato,
    };

/// Estilo del nivel según el tema (DESIGN.md §4.2): color de fondo, de texto y de borde, e icono.
EstiloDeRiesgo estiloDeRiesgo(BuildContext context, NivelDeRiesgo nivel) {
  final c = Theme.of(context).extension<ColoresDeRiesgo>()!;
  return switch (nivel) {
    NivelDeRiesgo.bajo => c.bajo,
    NivelDeRiesgo.medio => c.medio,
    NivelDeRiesgo.alto => c.alto,
    NivelDeRiesgo.sinDato => c.sinDato,
  };
}

String etiquetaDeRiesgo(Textos t, NivelDeRiesgo nivel) => switch (nivel) {
      NivelDeRiesgo.bajo => t.riesgoBajo,
      NivelDeRiesgo.medio => t.riesgoMedio,
      NivelDeRiesgo.alto => t.riesgoAlto,
      NivelDeRiesgo.sinDato => t.sinDato,
    };

/// Icono de riesgo (DT-53, DU-1): Bajo círculo con marca, Medio triángulo, Alto octágono. La forma, y no solo el color, distingue el
/// nivel (WCAG 1.4.1). Lleva su etiqueta para el lector de pantalla.
class IconoDeRiesgo extends StatelessWidget {
  const IconoDeRiesgo({super.key, required this.nivel, this.tamano = 24});
  final NivelDeRiesgo nivel;
  final double tamano;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final e = estiloDeRiesgo(context, nivel);
    final etiqueta = switch (nivel) {
      NivelDeRiesgo.bajo => t.riesgoBajoSemantica,
      NivelDeRiesgo.medio => t.riesgoMedioSemantica,
      NivelDeRiesgo.alto => t.riesgoAltoSemantica,
      NivelDeRiesgo.sinDato => t.riesgoSinDatoSemantica,
    };
    return Icon(e.icono, color: e.borde, size: tamano, semanticLabel: etiqueta);
  }
}
