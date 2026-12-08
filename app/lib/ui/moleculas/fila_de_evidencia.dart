import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Evidencia de un diagnóstico (DESIGN.md P4): el identificador visible («Lectura L-20481») y el detalle bajo demanda.
/// Con `alAbrir` la fila lleva al dato original; sin destino, solo se expande: nunca finge ser tocable.
class FilaDeEvidencia extends StatefulWidget {
  const FilaDeEvidencia({super.key, required this.titulo, required this.detalle, this.alAbrir});
  final String titulo, detalle;
  final VoidCallback? alAbrir;

  @override
  State<FilaDeEvidencia> createState() => _EstadoFila();
}

class _EstadoFila extends State<FilaDeEvidencia> {
  bool _abierta = false;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final alAbrir = widget.alAbrir;
    final abierta = _abierta && alAbrir == null;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, mainAxisSize: MainAxisSize.min, children: [
      Semantics(
        button: true,
        expanded: alAbrir == null ? abierta : null,
        label: abierta ? t.ocultarDetalle(widget.titulo) : t.verDetalle(widget.titulo),
        excludeSemantics: true,
        child: InkWell(
          onTap: alAbrir ?? () => setState(() => _abierta = !_abierta),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: Tokens.objetivoMinimo),
            child: Row(children: [
              Expanded(child: Text(widget.titulo, style: Theme.of(context).textTheme.bodyLarge)),
              Icon(alAbrir != null ? Icons.open_in_new : (abierta ? Icons.expand_less : Icons.expand_more)),
            ]),
          ),
        ),
      ),
      if (abierta)
        Padding(
          padding: const EdgeInsets.only(bottom: Tokens.e3),
          child: Text(widget.detalle, style: Theme.of(context).textTheme.bodyMedium!.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
        ),
    ]);
  }
}
