import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';

/// Tarjeta de indicador (DESIGN.md P6): valor, unidad, comparación con el mes anterior y explicación en el icono.
class TarjetaDeIndicador extends StatelessWidget {
  const TarjetaDeIndicador({super.key, required this.titulo, required this.valor, required this.unidad,
    required this.explicacion, this.comparacion});
  final String titulo, valor, unidad, explicacion;
  final String? comparacion;

  @override
  Widget build(BuildContext context) => Card(
        margin: EdgeInsets.zero,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e4),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Expanded(child: Text(titulo, style: Theme.of(context).textTheme.bodyMedium)),
              Tooltip(message: explicacion, child: const Icon(Icons.info_outline, size: 20, semanticLabel: 'Más información')),
            ]),
            const SizedBox(height: Tokens.e2),
            Row(crossAxisAlignment: CrossAxisAlignment.baseline, textBaseline: TextBaseline.alphabetic, children: [
              Text(valor, style: Theme.of(context).textTheme.headlineSmall),
              const SizedBox(width: Tokens.e1),
              Text(unidad, style: Theme.of(context).textTheme.bodyMedium),
            ]),
            if (comparacion != null) ...[
              const SizedBox(height: Tokens.e1),
              Text(comparacion!, style: Theme.of(context).textTheme.bodySmall),
            ],
          ]),
        ),
      );
}
