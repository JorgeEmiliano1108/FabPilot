import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Diálogo de confirmación (DESIGN.md §5 y §9): título, resumen, consecuencia, la acción y «Cancelar», separados al menos 16 dp.
/// Devuelve `true` solo si la persona confirma.
Future<bool> mostrarConfirmacion(BuildContext context,
    {required String titulo, required List<String> resumen, required String consecuencia, required String confirmar, bool destructivo = false}) async {
  final r = await showDialog<bool>(
    context: context,
    builder: (c) => DialogoDeConfirmacion(titulo: titulo, resumen: resumen, consecuencia: consecuencia, confirmar: confirmar, destructivo: destructivo),
  );
  return r ?? false;
}

class DialogoDeConfirmacion extends StatelessWidget {
  const DialogoDeConfirmacion({super.key, required this.titulo, required this.resumen, required this.consecuencia, required this.confirmar, this.destructivo = false});
  final String titulo, consecuencia, confirmar;
  final List<String> resumen;
  final bool destructivo;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    void aceptar() => Navigator.of(context).pop(true);
    return AlertDialog(
      title: Text(titulo),
      content: SingleChildScrollView(
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          for (final r in resumen) Padding(padding: const EdgeInsets.only(bottom: Tokens.e1), child: Text(r, style: Theme.of(context).textTheme.bodyLarge)),
          const SizedBox(height: Tokens.e3),
          Text(consecuencia, style: Theme.of(context).textTheme.bodyMedium),
        ]),
      ),
      actionsOverflowButtonSpacing: Tokens.e4,
      actions: [
        BotonSecundario(texto: t.cancelar, alPulsar: () => Navigator.of(context).pop(false)),
        const SizedBox(width: Tokens.e4),
        destructivo ? BotonDestructivo(texto: confirmar, alPulsar: aceptar) : BotonPrincipal(texto: confirmar, alPulsar: aceptar),
      ],
    );
  }
}
