import 'package:flutter/widgets.dart';

import '../../../l10n/textos.dart';
import '../../../ui/plantillas/plantillas.dart';

/// Esqueleto: estructura y navegación. El contenido se construye en el Sprint 3 (ver DESIGN.md §8).
class PantallaNotificaciones extends StatelessWidget {
  const PantallaNotificaciones({super.key});

  @override
  Widget build(BuildContext context) => PlantillaDeEsqueleto(titulo: Textos.of(context).tituloNotificaciones);
}
