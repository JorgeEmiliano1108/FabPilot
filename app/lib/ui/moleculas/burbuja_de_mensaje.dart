import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/datos/modelos.dart';
import '../../nucleo/tema/tokens.dart';

/// S6: burbuja pura de la Conversación. Nunca muestra acciones de aprobación ni pago.
class BurbujaDeMensaje extends StatelessWidget {
  const BurbujaDeMensaje({super.key, required this.mensaje});
  final MensajeDeConversacionItem mensaje;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esPersona = mensaje.rol == 'persona';
    final nombre = esPersona ? t.chatTu : t.chatAsistente;
    final texto = switch (mensaje.estado) {
      'en_proceso' => t.chatEnProceso,
      'sin_evidencia_suficiente' => t.chatSinEvidencia,
      _ => mensaje.contenido,
    };
    return Align(
      alignment: esPersona ? Alignment.centerRight : Alignment.centerLeft,
      child: Card(
        color: esPersona ? Theme.of(context).colorScheme.primaryContainer
                         : Theme.of(context).colorScheme.surfaceContainerHighest,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e3),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(nombre, style: Theme.of(context).textTheme.labelLarge),
            const SizedBox(height: Tokens.e1),
            Text(texto.isEmpty ? t.chatSinEvidencia : texto, style: Theme.of(context).textTheme.bodyLarge),
            for (final cita in mensaje.citas)
              Padding(
                padding: const EdgeInsets.only(top: Tokens.e1),
                child: Text(
                  '${cita['referencia'] ?? ''}${cita['pagina'] != null ? ' · p.${cita['pagina']}' : ''}'
                  '${(cita['fuente'] ?? '').toString().isNotEmpty ? ' · ${cita['fuente']}' : ''}',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
          ]),
        ),
      ),
    );
  }
}
