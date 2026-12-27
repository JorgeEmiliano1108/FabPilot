import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Qué revisar primero (ADR 0069). Se vuelve a pedir al abrir: registrar un paro cambia las fechas y el costo.
final mantenimientoProvider = FutureProvider.autoDispose<List<EstimacionItem>>(
  (ref) => ref.watch(repositorioApiProvider).mantenimiento(),
);

/// La página no habla con el repositorio de datos (DT-106): corregir una Máquina pasa por aquí.
final corregirMaquinaProvider = Provider<Future<void> Function(int, {String? fechaCompra, double? costoHoraParo})>(
  (ref) => (id, {fechaCompra, costoHoraParo}) =>
      ref.read(repositorioApiProvider).corregirMaquina(id, fechaCompra: fechaCompra, costoHoraParo: costoHoraParo),
);
