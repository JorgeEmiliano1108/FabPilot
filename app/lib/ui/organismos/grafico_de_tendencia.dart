import 'package:flutter/material.dart';

import '../../nucleo/demo/modelos.dart';
import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Tendencia mensual de horas de paro (DESIGN.md P6). Barras con el valor legible y texto alternativo.
class GraficoDeTendencia extends StatelessWidget {
  const GraficoDeTendencia({super.key, required this.puntos});
  final List<TendenciaDemo> puntos;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    if (puntos.isEmpty) return const SizedBox.shrink();
    final maximo = puntos.map((p) => p.horas).reduce((a, b) => a > b ? a : b);
    final esquema = Theme.of(context).colorScheme;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(t.tendenciaMensual, style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: Tokens.e3),
      Semantics(
        label: puntos.map((p) => '${p.mes}: ${p.horas} ${t.horasUnidad}').join(', '),
        excludeSemantics: true,
        child: SizedBox(
          height: 180,
          child: Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
            for (final p in puntos)
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: Tokens.e1),
                  child: Column(mainAxisAlignment: MainAxisAlignment.end, children: [
                    Text(p.horas.toStringAsFixed(1), style: Theme.of(context).textTheme.bodySmall),
                    const SizedBox(height: Tokens.e1),
                    Container(
                      height: maximo == 0 ? 2 : (p.horas / maximo) * 120 + 2,
                      decoration: BoxDecoration(color: esquema.primary, borderRadius: BorderRadius.circular(Tokens.rRadioCampo)),
                    ),
                    const SizedBox(height: Tokens.e1),
                    Text(p.mes.substring(5), style: Theme.of(context).textTheme.bodySmall),
                  ]),
                ),
              ),
          ]),
        ),
      ),
    ]);
  }
}
