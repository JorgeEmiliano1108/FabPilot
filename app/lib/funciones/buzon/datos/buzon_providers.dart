import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// RF-35. La página no habla con el repositorio de datos (DT-106): pasa por aquí.
final enviarRecomendacionProvider = Provider<Future<void> Function(String texto)>(
  (ref) => (texto) => ref.read(repositorioApiProvider).enviarRecomendacion(texto),
);

/// Buzón que lee el administrador de la aplicación: empieza por la primera página y crece con «Cargar más».
class BuzonNotifier extends AsyncNotifier<PaginaDeRecomendaciones> {
  int _pagina = 1;

  @override
  Future<PaginaDeRecomendaciones> build() {
    _pagina = 1;
    return ref.watch(repositorioApiProvider).recomendaciones();
  }

  /// Si falla, lanza y conserva lo ya leído.
  Future<void> cargarMas() async {
    final previa = state.value;
    if (previa == null) return;
    final siguiente = await ref.read(repositorioApiProvider).recomendaciones(pagina: _pagina + 1);
    if (!ref.mounted) return;
    _pagina++;
    state = AsyncData(PaginaDeRecomendaciones(total: siguiente.total, items: [...previa.items, ...siguiente.items]));
  }
}

final buzonProvider = AsyncNotifierProvider.autoDispose<BuzonNotifier, PaginaDeRecomendaciones>(BuzonNotifier.new);
