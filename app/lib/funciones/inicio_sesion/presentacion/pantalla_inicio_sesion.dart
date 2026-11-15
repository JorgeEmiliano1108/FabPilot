import 'package:flutter/material.dart';

import '../../../l10n/textos.dart';

/// Esqueleto: estructura y navegación. El contenido se construye en el Sprint 1 (ver DESIGN.md §8).
class PantallaInicioSesion extends StatelessWidget {
  const PantallaInicioSesion({super.key});

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Center(child: Semantics(header: true, child: Text(t.tituloInicioSesion, style: Theme.of(context).textTheme.headlineSmall)));
  }
}
