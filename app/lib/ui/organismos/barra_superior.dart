import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';

/// Barra superior de las pantallas de nivel superior (DESIGN §5): menú, título, nombre de la PYME y campana.
/// Es pura: recibe los textos y los callbacks; no lee sesión, red ni navegación.
class BarraSuperior extends StatelessWidget implements PreferredSizeWidget {
  const BarraSuperior({
    super.key,
    required this.titulo,
    required this.nombrePyme,
    this.alAbrirMenu,
    this.sinLeer,
    this.alAbrirNotificaciones,
  });

  final String titulo;
  final String nombrePyme;

  /// Sin callback no hay menú: el cajón es permanente (ancho expandido).
  final VoidCallback? alAbrirMenu;

  /// Sin valor no hay campana: el rol no la ofrece.
  final int? sinLeer;
  final VoidCallback? alAbrirNotificaciones;

  @override
  Size get preferredSize => const Size.fromHeight(kToolbarHeight);

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return AppBar(
      automaticallyImplyLeading: false,
      leading: alAbrirMenu == null ? null : IconButton(icon: const Icon(Icons.menu), tooltip: t.abrirMenu, onPressed: alAbrirMenu),
      titleSpacing: alAbrirMenu == null ? Tokens.margenLateral : 0,
      title: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(titulo, style: Theme.of(context).textTheme.titleLarge),
        Text(nombrePyme, style: Theme.of(context).textTheme.bodyMedium, maxLines: 1, overflow: TextOverflow.ellipsis),
      ]),
      actions: [
        if (sinLeer != null && alAbrirNotificaciones != null)
          IconButton(
            tooltip: t.notificacionesConConteo(sinLeer!),
            onPressed: alAbrirNotificaciones,
            icon: Badge(isLabelVisible: sinLeer! > 0, label: Text('$sinLeer'), child: const Icon(Icons.notifications_outlined)),
          ),
      ],
    );
  }
}
