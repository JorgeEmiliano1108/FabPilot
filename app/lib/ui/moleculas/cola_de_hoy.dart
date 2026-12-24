import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// «Lo primero» (ADR 0066): lo que conviene atender antes que el resto, con una sola acción.
/// Destaca por tamaño y forma, no con más color: el riesgo lo dice su chip.
class TarjetaDestacada extends StatelessWidget {
  const TarjetaDestacada({
    super.key,
    required this.origen,
    required this.titulo,
    required this.detalle,
    required this.pie,
    required this.accion,
    required this.alPulsar,
  });

  final Widget origen;
  final String titulo, detalle;

  /// Sin texto no hay botón: la tarjeta sigue respondiendo al toque.
  final String? accion;
  final List<Widget> pie;
  final VoidCallback alPulsar;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    final texto = Theme.of(context).textTheme;
    final radio = BorderRadius.circular(Tokens.rRadioDestacada);
    final grande = MediaQuery.textScalerOf(context).scale(14) > 14 * 1.3;
    final resto = <Widget>[
      if (detalle.isNotEmpty) ...[
        const SizedBox(height: Tokens.e1),
        Text(detalle, style: texto.bodyLarge),
      ],
      const SizedBox(height: Tokens.e3),
      Wrap(spacing: Tokens.e2, runSpacing: Tokens.e1, crossAxisAlignment: WrapCrossAlignment.center, children: pie),
    ];
    final boton = <Widget>[
      if (accion != null) ...[
        const SizedBox(height: Tokens.e4),
        BotonPrincipal(texto: accion!, alPulsar: alPulsar, planta: true),
      ],
    ];
    return Material(
      color: esquema.surfaceContainerLowest,
      shape: RoundedRectangleBorder(borderRadius: radio, side: BorderSide(color: esquema.primary, width: 2)),
      child: InkWell(
        borderRadius: radio,
        onTap: alPulsar,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e4),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Align(alignment: Alignment.centerLeft, child: origen),
            const SizedBox(height: Tokens.e3),
            Text(titulo, style: grande ? texto.titleMedium : texto.headlineSmall),
            // Con letra grande la acción va antes que el detalle: si no, queda fuera de la pantalla.
            if (grande) ...[...boton, ...resto] else ...[...resto, ...boton],
          ]),
        ),
      ),
    );
  }
}

/// Una fila compacta de «Después»: varias comparten contenedor y se separan con una línea.
class FilaDeCola extends StatelessWidget {
  const FilaDeCola({super.key, required this.origen, required this.titulo, required this.detalle, required this.pie, required this.alPulsar, this.elegida = false});

  final Widget origen;
  final String titulo, detalle;
  final List<Widget> pie;
  final VoidCallback alPulsar;

  /// En dos paneles, la fila cuyo detalle se está viendo.
  final bool elegida;

  @override
  Widget build(BuildContext context) {
    final texto = Theme.of(context).textTheme;
    return Semantics(
      selected: elegida,
      child: InkWell(
      onTap: alPulsar,
      child: Ink(
        color: elegida ? Theme.of(context).colorScheme.secondaryContainer : null,
        child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: Tokens.objetivoPlanta, minWidth: double.infinity),
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e3),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            origen,
            const SizedBox(height: Tokens.e1),
            Text(titulo, style: texto.titleMedium),
            if (detalle.isNotEmpty) Text(detalle, style: texto.bodyMedium),
            const SizedBox(height: Tokens.e2),
            Wrap(spacing: Tokens.e2, runSpacing: Tokens.e1, crossAxisAlignment: WrapCrossAlignment.center, children: pie),
          ]),
        ),
      ),
      ),
      ),
    );
  }
}
