import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';

final borradoresProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).borradores());

/// P5 · Borradores de orden: el Asistente de IA propone, el Administrador R-01 decide (principio rector).
class PantallaBorradores extends ConsumerWidget {
  const PantallaBorradores({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final esAdmin = ref.watch(sesionProvider).rol == Rol.r01;
    final estado = estadoDesdeAsync(ref.watch(borradoresProvider));

    return PlantillaDeLista(
      estado: estado,
      mensajeVacio: t.sinBorradores,
      iconoVacio: Icons.description_outlined,
      alReintentar: () => ref.invalidate(borradoresProvider),
      constructor: (borradores) => Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: Column(children: [
          for (final b in borradores)
            Padding(
              padding: const EdgeInsets.only(bottom: Tokens.e3),
              child: TarjetaDeBorrador(
                borrador: b,
                alAprobar: esAdmin ? () => _decidir(ref, b.id, true) : null,
                alRechazar: esAdmin ? () => _decidir(ref, b.id, false) : null,
              ),
            ),
        ]),
      ),
    );
  }

  Future<void> _decidir(WidgetRef ref, int id, bool aprobar) async {
    await ref.read(repositorioApiProvider).decidirBorrador(id, aprobar: aprobar);
    ref.invalidate(borradoresProvider);
  }
}
