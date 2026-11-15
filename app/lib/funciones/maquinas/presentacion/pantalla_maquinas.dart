import 'package:flutter/material.dart';

import '../../../l10n/textos.dart';

/// Esqueleto: estructura y navegación. El contenido se construye en el Sprint 2 (ver DESIGN.md §8).
class PantallaMaquinas extends StatelessWidget {
  const PantallaMaquinas({super.key});

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Center(child: Semantics(header: true, child: Text(t.tituloMaquinas, style: Theme.of(context).textTheme.headlineSmall)));
  }
}
