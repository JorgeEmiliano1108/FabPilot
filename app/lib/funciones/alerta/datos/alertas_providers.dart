import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Alertas de la PYME (RF-06, RF-07). Dueño único del dato: Alerta, Hub y Hoy lo observan.
final alertasProvider = FutureProvider(
  (ref) => ref.watch(repositorioApiProvider).alertas(),
);

/// Una Alerta concreta por ID: es la identidad de la ruta `/alertas/:alertaId`.
final alertaProvider = FutureProvider.family<AlertaItem, int>(
  (ref, id) => ref.watch(repositorioApiProvider).alerta(id),
);

/// Opinión sobre la utilidad de una Alerta. La página no habla con el repositorio de datos (DT-106).
final opinarDeAlertaProvider = Provider<Future<void> Function({required int alertaId, required String valor})>(
  (ref) => ({required alertaId, required valor}) =>
      ref.read(repositorioApiProvider).enviarFeedback(tipo: 'utilidad', referenciaId: alertaId, valor: valor),
);

/// Evidencia citada por una Alerta: un Paro o un Manual por id. La hoja de evidencia no habla con el repositorio de datos (DT-106).
final paroDeEvidenciaProvider = Provider<Future<ParoItem> Function(int id)>((ref) => (id) => ref.read(repositorioApiProvider).paro(id));
final manualDeEvidenciaProvider = Provider<Future<ManualItem> Function(int id)>((ref) => (id) => ref.read(repositorioApiProvider).manual(id));
