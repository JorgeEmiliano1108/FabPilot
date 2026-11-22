import 'package:flutter/material.dart';

import '../../nucleo/demo/modelos.dart';
import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

String _monto(double v) => '\$${v.toStringAsFixed(2)} MXN';

/// Tarjeta de borrador (DESIGN.md P5): repuesto, monto, máquina, antigüedad y chip «Borrador»/estado.
class TarjetaDeBorrador extends StatelessWidget {
  const TarjetaDeBorrador({super.key, required this.borrador, required this.alAbrir});
  final BorradorDemo borrador;
  final VoidCallback alAbrir;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final estado = switch (borrador.estado) {
      'aprobado' => EstadoDeDominio.aprobado,
      'rechazado' => EstadoDeDominio.rechazado,
      _ => EstadoDeDominio.borrador,
    };
    return Card(
      margin: const EdgeInsets.fromLTRB(Tokens.margenLateral, 0, Tokens.margenLateral, Tokens.e3),
      child: InkWell(
        borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
        onTap: alAbrir,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e4),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Expanded(child: Text(borrador.repuestoNombre ?? borrador.descripcion, style: Theme.of(context).textTheme.titleMedium)),
              ChipDeEstado(estado: estado),
            ]),
            const SizedBox(height: Tokens.e2),
            Text(_monto(borrador.monto), style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: Tokens.e1),
            Text('${t.maquina}: ${borrador.maquinaNombre}', style: Theme.of(context).textTheme.bodyMedium),
            Text(fechaCorta(borrador.creadoEn), style: Theme.of(context).textTheme.bodySmall),
          ]),
        ),
      ),
    );
  }
}
