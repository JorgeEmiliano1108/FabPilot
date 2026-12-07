import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/datos/modelos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';
import '../moleculas/burbuja_de_mensaje.dart';

/// S6: organismo puro de la hoja de chat. No lee providers ni red (ADR 0022).
class PanelDeChat extends StatelessWidget {
  const PanelDeChat({super.key, required this.titulo, required this.mensajes,
      required this.controlador, required this.alEnviar, required this.alCerrar, this.enviando = false});
  final String titulo;
  final List<MensajeDeConversacionItem> mensajes;
  final TextEditingController controlador;
  final VoidCallback alEnviar;
  final VoidCallback alCerrar;
  final bool enviando;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Column(children: [
      Text(titulo, style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: Tokens.e1),
      Text(t.chatAviso, style: Theme.of(context).textTheme.bodyMedium),
      const SizedBox(height: Tokens.e2),
      Expanded(
        child: ListView.builder(
          itemCount: mensajes.length,
          itemBuilder: (_, i) => Padding(
            padding: const EdgeInsets.only(bottom: Tokens.e2),
            child: BurbujaDeMensaje(mensaje: mensajes[i]),
          ),
        ),
      ),
      const SizedBox(height: Tokens.e2),
      Row(children: [
        Expanded(child: CampoDeTexto(etiqueta: t.chatPregunta, controlador: controlador, habilitado: !enviando)),
        const SizedBox(width: Tokens.e2),
        BotonPrincipal(texto: t.chatEnviar, alPulsar: alEnviar, cargando: enviando),
      ]),
      const SizedBox(height: Tokens.e2),
      Align(alignment: Alignment.centerRight,
          child: TextButton(onPressed: alCerrar, child: Text(t.chatCerrar))),
    ]);
  }
}
