import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Estado vacío (DESIGN.md §5 y §7): icono, mensaje que explica por qué y la acción posible.
class EstadoVacio extends StatelessWidget {
  const EstadoVacio({super.key, required this.icono, required this.mensaje, this.accion, this.alAccionar});
  final IconData icono;
  final String mensaje;
  final String? accion;
  final VoidCallback? alAccionar;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e6),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            ExcludeSemantics(child: Icon(icono, size: 48, color: Theme.of(context).colorScheme.onSurfaceVariant)),
            const SizedBox(height: Tokens.e4),
            Text(mensaje, textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyLarge),
            if (accion != null) ...[
              const SizedBox(height: Tokens.e4),
              BotonSecundario(texto: accion!, alPulsar: alAccionar),
            ],
          ]),
        ),
      );
}
