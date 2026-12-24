import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/cache.dart';

/// Cola «Hoy»: un solo recurso del servidor que ya trae los tres grupos
/// priorizados y con su error local. La caché de lectura conserva la última
/// respuesta buena si se cae la red.
/// Se descarta al salir de la pantalla: al volver se pide de nuevo y no muestra trabajo ya atendido.
final hoyProvider = FutureProvider.autoDispose<ColaDeHoy>(
  (ref) => conCache(ref, 'hoy', () => ref.watch(repositorioApiProvider).hoy()),
);
