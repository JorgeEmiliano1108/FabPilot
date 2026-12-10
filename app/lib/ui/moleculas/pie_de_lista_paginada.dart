import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Pie de una lista que el servidor pagina (RF-21, DT-64): dice cuántos se ven del total,
/// amplía con un objetivo táctil de planta y, si falla, conserva lo ya leído y ofrece reintentar.
class PieDeListaPaginada extends StatelessWidget {
  const PieDeListaPaginada({
    super.key,
    required this.mostrados,
    required this.total,
    this.cargando = false,
    this.error,
    required this.alCargarMas,
    this.alReintentar,
  });

  final int mostrados;
  final int total;
  final bool cargando;
  final String? error;
  final VoidCallback alCargarMas;
  final VoidCallback? alReintentar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final tema = Theme.of(context);
    final hayMas = mostrados < total;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: Tokens.e3),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Text(t.mostrandoDeTotal(mostrados, total),
            textAlign: TextAlign.center, style: tema.textTheme.bodyMedium),
        if (error != null) ...[
          const SizedBox(height: Tokens.e2),
          Row(children: [
            Icon(Icons.error_outline, size: 18, color: tema.colorScheme.error),
            const SizedBox(width: Tokens.e1),
            Expanded(child: Text(error!, style: tema.textTheme.bodyMedium)),
          ]),
          TextButton(onPressed: alReintentar ?? alCargarMas, child: Text(t.reintentar)),
        ] else if (hayMas) ...[
          const SizedBox(height: Tokens.e2),
          BotonSecundario(texto: t.cargarMas, alPulsar: cargando ? null : alCargarMas, cargando: cargando),
        ],
      ]),
    );
  }
}
