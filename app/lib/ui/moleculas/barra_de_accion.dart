import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';

/// La acción de planta, fija al pie de la pantalla y fuera del desplazamiento (DESIGN §P3, §P28).
class BarraDeAccion extends StatelessWidget {
  const BarraDeAccion({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    return Container(
      width: double.infinity,
      decoration: BoxDecoration(
        color: esquema.surfaceContainerLowest,
        border: Border(top: BorderSide(color: esquema.outlineVariant)),
      ),
      padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.e2, Tokens.margenLateral, Tokens.e2),
      // La acción ocupa todo el ancho: sin esto el botón encoge y la barra parece una caja suelta.
      child: SafeArea(top: false, child: SizedBox(width: double.infinity, child: child)),
    );
  }
}
