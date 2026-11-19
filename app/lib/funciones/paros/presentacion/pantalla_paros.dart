import 'package:flutter/widgets.dart';

import '../../../l10n/textos.dart';
import '../../../ui/plantillas/plantillas.dart';

/// Esqueleto: estructura y navegación. El contenido se construye en el Sprint 1 (ver DESIGN.md §8).
class PantallaParos extends StatelessWidget {
  const PantallaParos({super.key});

  @override
  Widget build(BuildContext context) => PlantillaDeEsqueleto(titulo: Textos.of(context).tituloParos);
}
