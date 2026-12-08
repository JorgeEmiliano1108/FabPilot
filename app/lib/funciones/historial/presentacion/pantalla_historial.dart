import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../../paros/datos/paros_notifier.dart';

/// RF-21: el servidor filtra por Máquina. Reacciona al dueño único de Paros para que
/// cerrar un paro en P-06 se vea aquí sin recargar a mano.
final historialProvider = FutureProvider.family<List<ParoItem>, int?>((ref, maquinaId) {
  ref.watch(parosProvider);
  return ref.watch(repositorioApiProvider).paros(maquinaId: maquinaId);
});
class PantallaHistorial extends ConsumerStatefulWidget {
  const PantallaHistorial({super.key});

  @override
  ConsumerState<PantallaHistorial> createState() => _EstadoHistorial();
}

class _EstadoHistorial extends ConsumerState<PantallaHistorial> {
  int? _maquinaId;
  String? _maquinaNombre;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
    final nombresDeMaquina = {
      for (final m in maquinasAsync.value ?? const <MaquinaPanel>[]) m.id: m.nombre,
    };
    final estado = estadoDesdeAsync(ref.watch(historialProvider(_maquinaId)));

    return Column(children: [
      Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: SelectorDeMaquina(
          maquinas: nombres,
          seleccion: _maquinaNombre,
          alElegir: (nombre) {
            final elegida = maquinasAsync.value?.where((m) => m.nombre == nombre).firstOrNull;
            setState(() {
              _maquinaNombre = nombre;
              _maquinaId = elegida?.id;
            });
          },
        ),
      ),
      Expanded(
        child: ListaPerezosa<ParoItem>(
          estado: estado,
          mensajeVacio: t.sinParos,
          iconoVacio: Icons.history_outlined,
          alReintentar: () => ref.invalidate(historialProvider(_maquinaId)),
          padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral),
          itemBuilder: (context, p) => TarjetaDeParo(paro: p, nombreDeMaquina: nombresDeMaquina[p.maquinaId] ?? ''),
        ),
      ),
    ]);
  }
}
