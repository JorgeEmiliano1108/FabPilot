import 'package:flutter/material.dart';

import '../../nucleo/demo/modelos.dart';
import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';
import '../moleculas/barra_de_riesgo.dart';

/// Nivel de riesgo para la demo: por encima del umbral es alto; a partir del 72 % del umbral, medio; el resto, bajo.
/// DU-4 sigue abierta: esta regla vive en un solo lugar para poder cambiarla.
NivelDeRiesgo nivelDeRiesgo(double puntaje, double umbral) =>
    puntaje >= umbral ? NivelDeRiesgo.alto : puntaje >= umbral * 0.72 ? NivelDeRiesgo.medio : NivelDeRiesgo.bajo;

/// Tarjeta de máquina (DESIGN.md P2): nombre, nivel con forma y color, y puntaje contra umbral.
class TarjetaDeMaquina extends StatelessWidget {
  const TarjetaDeMaquina({super.key, required this.maquina, required this.alAbrir});
  final MaquinaDemo maquina;
  final VoidCallback alAbrir;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final nivel = nivelDeRiesgo(maquina.puntajeRiesgo, maquina.umbral);
    return Card(
      margin: const EdgeInsets.only(bottom: Tokens.e3),
      child: InkWell(
        borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
        onTap: alAbrir,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e4),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Expanded(child: Text(maquina.nombre, style: Theme.of(context).textTheme.titleMedium)),
              IconoDeRiesgo(nivel: nivel),
              const SizedBox(width: Tokens.e1),
              ChipDeEstado(estado: switch (nivel) {
                NivelDeRiesgo.bajo => EstadoDeDominio.riesgoBajo,
                NivelDeRiesgo.medio => EstadoDeDominio.riesgoMedio,
                NivelDeRiesgo.alto => EstadoDeDominio.riesgoAlto,
              }),
            ]),
            const SizedBox(height: Tokens.e3),
            BarraDeRiesgo(puntaje: maquina.puntajeRiesgo, umbral: maquina.umbral, nivel: nivel),
            const SizedBox(height: Tokens.e2),
            Row(children: [
              Icon(maquina.alertaActiva == null ? Icons.check_circle_outline : Icons.notification_important_outlined, size: 18),
              const SizedBox(width: Tokens.e1),
              Text(maquina.alertaActiva == null ? t.sinAlertaActiva : t.verAlerta, style: Theme.of(context).textTheme.bodyMedium),
            ]),
          ]),
        ),
      ),
    );
  }
}
