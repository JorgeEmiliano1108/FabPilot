import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/datos/modelos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';
import '../moleculas/burbuja_de_mensaje.dart';

/// S6: organismo puro de la hoja de chat. No lee providers ni red (ADR 0022).
class PanelDeChat extends StatelessWidget {
  const PanelDeChat({super.key, required this.titulo, required this.mensajes,
      required this.controlador, required this.alEnviar, required this.alCerrar,
      this.enviando = false, this.maxCaracteres});
  final String titulo;
  final List<MensajeDeConversacionItem> mensajes;
  final TextEditingController controlador;
  final VoidCallback? alEnviar;
  final VoidCallback alCerrar;
  final bool enviando;
  final int? maxCaracteres;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    // Título y aviso viven en la lista, no en el pie fijo: en pantallas pequeñas con
    // el teclado abierto el pie debe dejarle altura a los mensajes.
    final encabezado = Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(titulo, style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: Tokens.e1),
      Text(t.chatAviso, style: Theme.of(context).textTheme.bodyMedium),
      const SizedBox(height: Tokens.e2),
    ]);
    return Column(children: [
      Expanded(
        child: ListView.builder(
          itemCount: mensajes.length + 1,
          itemBuilder: (_, i) => i == 0
              ? encabezado
              : Padding(
                  padding: const EdgeInsets.only(bottom: Tokens.e2),
                  child: BurbujaDeMensaje(mensaje: mensajes[i - 1]),
                ),
        ),
      ),
      const SizedBox(height: Tokens.e2),
      CampoDeTexto(etiqueta: t.chatPregunta, controlador: controlador, habilitado: !enviando,
          maxCaracteres: maxCaracteres, maxLineas: 3),
      const SizedBox(height: Tokens.e2),
      Align(
        alignment: Alignment.centerRight,
        child: BotonPrincipal(texto: t.chatEnviar, alPulsar: alEnviar, cargando: enviando),
      ),
      const SizedBox(height: Tokens.e2),
      Align(alignment: Alignment.centerRight,
          child: TextButton(onPressed: alCerrar, child: Text(t.chatCerrar))),
    ]);
  }
}
