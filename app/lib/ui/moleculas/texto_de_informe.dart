import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';
import '../atomos/fechas.dart';

final _marcaIso = RegExp(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?([+-]\d{2}:\d{2}|Z)');

/// El informe técnico llega en un Markdown muy corto (`reportes/plantilla.py`): título, secciones,
/// viñetas y una regla. Solo se entiende eso; no hace falta una dependencia de Markdown.
class TextoDeInforme extends StatelessWidget {
  const TextoDeInforme(this.markdown, {super.key});
  final String markdown;

  @override
  Widget build(BuildContext context) {
    final temas = Theme.of(context).textTheme;
    return SelectionArea(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        for (final linea in markdown.split('\n'))
          if (linea.trim().isNotEmpty) _linea(context, temas, linea),
      ]),
    );
  }

  Widget _linea(BuildContext context, TextTheme temas, String linea) {
    if (linea == '---') return const Divider();
    final texto = linea.replaceAllMapped(_marcaIso, (m) => fechaHoraLocal(context, m[0]!));
    for (final (marca, estilo) in [('## ', temas.titleMedium), ('# ', temas.titleLarge)]) {
      if (texto.startsWith(marca)) {
        return Padding(
          padding: const EdgeInsets.only(top: Tokens.e2),
          child: Semantics(header: true, child: Text(texto.substring(marca.length), style: estilo)),
        );
      }
    }
    final vineta = texto.startsWith('- ');
    return Padding(
      padding: const EdgeInsets.only(top: Tokens.e1),
      child: Text(vineta ? '• ${texto.substring(2)}' : texto, style: temas.bodyMedium),
    );
  }
}
