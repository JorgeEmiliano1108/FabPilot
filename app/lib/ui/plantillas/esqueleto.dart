import 'package:flutter/material.dart';

/// Pantalla que todavía no se construye: solo el título, con la misma semántica en toda la app.
/// Las páginas no repiten esta estructura; la componen (ADR 0022).
class PlantillaDeEsqueleto extends StatelessWidget {
  const PlantillaDeEsqueleto({super.key, required this.titulo});

  final String titulo;

  @override
  Widget build(BuildContext context) => Center(
        child: Semantics(
          header: true,
          child: Text(titulo, style: Theme.of(context).textTheme.headlineSmall),
        ),
      );
}
