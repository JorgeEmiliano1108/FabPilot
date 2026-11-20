import 'package:flutter/material.dart';

import '../../nucleo/demo/modelos.dart';
import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Detalle simple de una máquina sin alerta activa (DESIGN.md P2): puntaje, umbral y últimos paros.
Future<void> mostrarDetalleDeMaquina(BuildContext context, MaquinaDemo maquina, List<ParoDemo> paros) => showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (c) {
        final t = Textos.of(c);
        final propios = paros.where((p) => p.maquinaId == maquina.id).take(4).toList();
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(maquina.nombre, style: Theme.of(c).textTheme.headlineSmall),
              const SizedBox(height: Tokens.e2),
              Text(t.puntajeContraUmbral(maquina.puntajeRiesgo.toStringAsFixed(2), maquina.umbral.toStringAsFixed(2))),
              const SizedBox(height: Tokens.e4),
              Text(t.ultimosParos, style: Theme.of(c).textTheme.titleMedium),
              const SizedBox(height: Tokens.e2),
              if (propios.isEmpty)
                Text(t.parosVacio)
              else
                for (final p in propios)
                  ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: const Icon(Icons.build_circle_outlined),
                    title: Text(p.causa),
                    subtitle: Text('${fechaCorta(p.inicio)} · ${duracionLegible(p.duracionHoras)}'),
                  ),
            ]),
          ),
        );
      },
    );
