import 'package:flutter/widgets.dart';

import '../../../l10n/textos.dart';
import '../../../ui/plantillas/plantillas.dart';

/// Esqueleto: estructura y navegación. El contenido se construye en el Sprint 2 (ver DESIGN.md §8).
class PantallaBorradores extends StatelessWidget {
  const PantallaBorradores({super.key});

  @override
  Widget build(BuildContext context) => PlantillaDeEsqueleto(titulo: Textos.of(context).tituloBorradores);
}
