import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../datos/demo/estado.dart';
import '../../../nucleo/demo/modelos.dart';
import '../../../datos/demo/proveedores.dart';
import '../../../l10n/textos.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/organismos/organismos.dart';
import '../../../ui/plantillas/plantillas.dart';

/// P3 · Paros (consulta). El registro y el cierre quedan fuera de la demo: aquí se leen los datos sembrados.
class PantallaParos extends ConsumerWidget {
  const PantallaParos({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final async = ref.watch(parosDemoProvider);
    final base = estadoDeAsync(async, mensajeDeError: t.estadoErrorCuerpo);
    final estado = base is ConDatos<List<ParoDemo>> && base.datos.isEmpty ? const Vacio<List<ParoDemo>>() : base;
    return PlantillaDeLista<List<ParoDemo>>(
      estado: estado,
      mensajeVacio: t.parosVacio,
      iconoVacio: iconoVacioParos,
      alReintentar: () => ref.invalidate(parosDemoProvider),
      constructor: (paros) {
        final ordenados = [...paros]..sort((a, b) {
            if (a.abierto != b.abierto) return a.abierto ? -1 : 1;
            return b.inicio.compareTo(a.inicio);
          });
        return Column(children: [
          const SizedBox(height: 16),
          for (final p in ordenados) TarjetaDeParo(paro: p, destacado: p.abierto),
        ]);
      },
    );
  }
}
