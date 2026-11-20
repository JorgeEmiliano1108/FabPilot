import 'package:flutter/material.dart';

import '../../nucleo/demo/modelos.dart';
import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Tarjeta de paro (DESIGN.md P3): máquina, causa, tipo, inicio y duración, con el estado como chip.
class TarjetaDeParo extends StatelessWidget {
  const TarjetaDeParo({super.key, required this.paro, this.destacado = false});
  final ParoDemo paro;
  final bool destacado;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final tipo = paro.tipo == 'planificado' ? t.paroPlanificado : t.paroNoPlanificado;
    return Card(
      margin: const EdgeInsets.fromLTRB(Tokens.margenLateral, 0, Tokens.margenLateral, Tokens.e3),
      color: destacado ? Theme.of(context).colorScheme.primaryContainer : null,
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text(paro.maquinaNombre, style: Theme.of(context).textTheme.titleMedium)),
            ChipDeEstado(estado: paro.abierto ? EstadoDeDominio.abierto : EstadoDeDominio.cerrado),
          ]),
          const SizedBox(height: Tokens.e2),
          Text(paro.causa, style: Theme.of(context).textTheme.bodyLarge),
          const SizedBox(height: Tokens.e2),
          Wrap(spacing: Tokens.e4, runSpacing: Tokens.e1, children: [
            Text(tipo, style: Theme.of(context).textTheme.bodyMedium),
            Text('${t.inicio}: ${fechaCorta(paro.inicio)}', style: Theme.of(context).textTheme.bodyMedium),
            Text('${t.duracion}: ${duracionLegible(paro.duracionHoras)}', style: Theme.of(context).textTheme.bodyMedium),
          ]),
        ]),
      ),
    );
  }
}
