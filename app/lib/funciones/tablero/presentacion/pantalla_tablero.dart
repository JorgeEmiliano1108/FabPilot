import 'package:flutter/material.dart';

import '../../../l10n/textos.dart';

/// Esqueleto: estructura y navegación. El contenido se construye en el Sprint 3 (ver DESIGN.md §8).
class PantallaTablero extends StatelessWidget {
  const PantallaTablero({super.key});

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Center(child: Semantics(header: true, child: Text(t.tituloTablero, style: Theme.of(context).textTheme.headlineSmall)));
  }
}
