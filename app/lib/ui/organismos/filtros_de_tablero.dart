import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';
import '../atomos/otros.dart';

/// Filtros de P6: máquina (incluye «Todas») y mes (actual o anterior). Widgets Material viven aquí, no en la página.
class FiltrosDeTablero extends StatelessWidget {
  const FiltrosDeTablero({super.key, required this.maquinas, required this.maquina, required this.alCambiarMaquina,
    required this.mes, required this.alCambiarMes, required this.todas, required this.etiquetaActual, required this.etiquetaAnterior});
  final List<(int, String)> maquinas;
  final int? maquina;
  final ValueChanged<int?> alCambiarMaquina;
  final bool mes;
  final ValueChanged<bool> alCambiarMes;
  final String todas, etiquetaActual, etiquetaAnterior;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          DropdownButtonFormField<int?>(
            initialValue: maquina,
            decoration: const InputDecoration(border: OutlineInputBorder(), isDense: true),
            items: [DropdownMenuItem<int?>(value: null, child: Text(todas)),
              for (final (id, nombre) in maquinas) DropdownMenuItem<int?>(value: id, child: Text(nombre))],
            onChanged: alCambiarMaquina,
          ),
          const SizedBox(height: Tokens.e3),
          ControlSegmentado<bool>(
            opciones: [OpcionSegmentada(false, etiquetaAnterior), OpcionSegmentada(true, etiquetaActual)],
            seleccion: mes,
            alCambiar: alCambiarMes,
          ),
        ]),
      );
}
