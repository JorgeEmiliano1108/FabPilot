import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// S7: molécula pura. Dos respuestas equilibradas, sin color como única señal.
class BotoneraDeFeedback extends StatelessWidget {
  const BotoneraDeFeedback({super.key, required this.etiqueta, required this.alSi, required this.alNo});
  final String etiqueta;
  final VoidCallback alSi;
  final VoidCallback alNo;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(etiqueta, style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: Tokens.e2),
      Row(children: [
        Expanded(child: BotonSecundario(texto: t.feedbackSi, alPulsar: alSi)),
        const SizedBox(width: Tokens.e3),
        Expanded(child: BotonSecundario(texto: t.feedbackNo, alPulsar: alNo)),
      ]),
    ]);
  }
}
