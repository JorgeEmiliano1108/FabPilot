import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// RF-12: bandeja de notificaciones de la PYME.
final notificacionesProvider = FutureProvider<List<Notificacion>>((ref) => ref.watch(repositorioApiProvider).notificaciones());

/// Acciones de la bandeja. La página no habla con el repositorio de datos (DT-106): pasa por aquí.
class AccionesDeNotificaciones {
  AccionesDeNotificaciones(this._ref);
  final Ref _ref;

  Future<void> marcarLeida(int id) => _ref.read(repositorioApiProvider).marcarNotificacionLeida(id);

  Future<void> marcarTodasLeidas() => _ref.read(repositorioApiProvider).marcarTodasNotificacionesLeidas();
}

final accionesDeNotificacionesProvider = Provider((ref) => AccionesDeNotificaciones(ref));
