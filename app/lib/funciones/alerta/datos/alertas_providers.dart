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
