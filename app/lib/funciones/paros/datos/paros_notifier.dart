import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Dueño único del estado de los Paros de la app (RF-05, RF-21).
/// Las pantallas solo observan; crear y cerrar recargan aquí, no en cada pantalla.
class ParosNotifier extends AsyncNotifier<List<ParoItem>> {
  @override
  Future<List<ParoItem>> build() => ref.watch(repositorioApiProvider).paros();

  Future<void> crear({
    required int maquina, required DateTime inicio, DateTime? fin,
    required String tipo, required String causa, String? uuidCliente,
  }) async {
    await ref.read(repositorioApiProvider).crearParo(
          maquina: maquina, inicio: inicio, fin: fin, tipo: tipo, causa: causa, uuidCliente: uuidCliente,
        );
    await refrescar();
  }

  /// RF-05: cerrar y volver a leer en una sola operación, para que P3 y RF-21 vean lo mismo.
  Future<void> cerrar(int id, DateTime fin) async {
    await ref.read(repositorioApiProvider).cerrarParo(id, fin);
    await refrescar();
  }

  Future<void> refrescar() async {
    state = const AsyncLoading<List<ParoItem>>();
    state = await AsyncValue.guard(() => ref.read(repositorioApiProvider).paros());
  }
}

final parosProvider = AsyncNotifierProvider<ParosNotifier, List<ParoItem>>(ParosNotifier.new);
