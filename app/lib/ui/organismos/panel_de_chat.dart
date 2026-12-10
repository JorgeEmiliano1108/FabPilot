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
    return LayoutBuilder(builder: (context, restricciones) {
      // En una pantalla de 480 dp con el resumen del diagnóstico al panel le quedan
      // ~190 dp: el pie en columna (campo + enviar + cerrar) no cabe. Bajo 300 dp el
      // pie se compacta: menos separación y cerrar junto a enviar, no debajo.
      final compacto = restricciones.maxHeight < 300;
      final separacion = SizedBox(height: compacto ? Tokens.e1 : Tokens.e2);
      final enviar = BotonPrincipal(texto: t.chatEnviar, alPulsar: alEnviar, cargando: enviando);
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
        separacion,
        CampoDeTexto(etiqueta: t.chatPregunta, controlador: controlador, habilitado: !enviando,
            maxCaracteres: maxCaracteres, maxLineas: compacto ? 1 : 3),
        separacion,
        if (compacto)
          Row(children: [
            Expanded(child: enviar),
            const SizedBox(width: Tokens.e2),
            IconButton(tooltip: t.chatCerrar, onPressed: alCerrar, icon: const Icon(Icons.close)),
          ])
        else ...[
          Align(alignment: Alignment.centerRight, child: enviar),
          const SizedBox(height: Tokens.e2),
          Align(alignment: Alignment.centerRight,
              child: TextButton(onPressed: alCerrar, child: Text(t.chatCerrar))),
        ],
        separacion,
      ]);
    });
  }
}
