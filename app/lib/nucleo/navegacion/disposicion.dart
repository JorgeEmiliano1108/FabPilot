import 'package:flutter/widgets.dart';

/// ¿Caben lista y detalle a la vez? Mide el ancho que queda para el contenido, no el de la ventana.
bool cabenDosPaneles(double anchoDisponible) => anchoDisponible >= 840;

/// Forma de la navegación según la ventana (DESIGN §3.4, ADR 0066). Es el único lugar que lo decide.
/// Un teléfono en horizontal no es «expandido»: la altura también cuenta.
enum Disposicion {
  compacta(anchoDeNavegacion: 0),
  mediana(anchoDeNavegacion: 80),
  expandida(anchoDeNavegacion: 360);

  const Disposicion({required this.anchoDeNavegacion});

  /// Ancho que ocupa la navegación lateral (riel o cajón permanente).
  final double anchoDeNavegacion;

  static Disposicion de(Size ventana) {
    if (ventana.width < 600 || ventana.height < 480) return compacta;
    return ventana.width < 840 ? mediana : expandida;
  }
}
