import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../moleculas/dialogo_de_confirmacion.dart';

/// Aviso breve tras una acción (DESIGN.md §9): dice el resultado, no «Éxito».
void mostrarAviso(BuildContext context, String mensaje) =>
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(mensaje)));

/// Confirmación de una decisión de borrador. Devuelve true solo si la persona confirma.
Future<bool> confirmarDecision(BuildContext context, {required bool aprobar, required List<String> resumen}) {
  final t = Textos.of(context);
  return mostrarConfirmacion(
    context,
    titulo: aprobar ? t.aprobar : t.rechazar,
    resumen: resumen,
    consecuencia: aprobar ? t.consecuenciaAprobar : t.consecuenciaRechazar,
    confirmar: t.confirmar,
    destructivo: !aprobar,
  );
}

/// Motivo opcional de rechazo. Devuelve null si se cancela.
Future<String?> pedirMotivoDeRechazo(BuildContext context, {required List<String> resumen}) async {
  final t = Textos.of(context);
  final controlador = TextEditingController();
  final confirmado = await showDialog<bool>(
    context: context,
    builder: (c) => AlertDialog(
      title: Text(t.rechazar),
      content: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
        for (final r in resumen) Padding(padding: const EdgeInsets.only(bottom: Tokens.e1), child: Text(r)),
        const SizedBox(height: Tokens.e3),
        TextField(controller: controlador, decoration: InputDecoration(labelText: t.motivoRechazo, border: const OutlineInputBorder())),
      ]),
      actions: [
        TextButton(onPressed: () => Navigator.of(c).pop(false), child: Text(t.cancelar)),
        FilledButton(onPressed: () => Navigator.of(c).pop(true), child: Text(t.confirmar)),
      ],
    ),
  );
  final motivo = controlador.text.trim();
  controlador.dispose();
  return confirmado == true ? motivo : null;
}
