import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Plan de mantenimiento de una Máquina (S4, RF-15/RF-16). Por máquina: dos máquinas no comparten caché.
final planProvider = FutureProvider.family<PlanDeMantenimientoItem, int>(
  (ref, id) => ref.watch(repositorioApiProvider).planDeMantenimiento(id),
);
