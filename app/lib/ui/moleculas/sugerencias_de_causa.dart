import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';

/// Causas recientes a un toque (DESIGN §P3, «reconocer, no recordar»). No sustituyen al campo: lo rellenan.
class SugerenciasDeCausa extends StatelessWidget {
  const SugerenciasDeCausa({super.key, required this.causas, required this.alElegir});

  final List<String> causas;
  final ValueChanged<String>? alElegir;

  @override
  Widget build(BuildContext context) => Wrap(spacing: Tokens.e2, runSpacing: Tokens.e2, children: [
        for (final causa in causas)
          OutlinedButton(onPressed: alElegir == null ? null : () => alElegir!(causa), child: Text(causa)),
      ]);
}
