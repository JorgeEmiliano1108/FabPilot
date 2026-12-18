import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/repositorio_api.dart';

/// Informe técnico Markdown de una Máquina (RF-22). Por máquina; se invalida al añadir una nota.
final informeProvider = FutureProvider.family<String, int>(
  (ref, id) => ref.watch(repositorioApiProvider).informe(id),
);

/// Nota técnica al informe: se guarda en la Bitácora de la Máquina. La página no habla con el repositorio de datos (DT-106).
final agregarNotaAlInformeProvider = Provider<Future<void> Function({required int maquina, required String nota})>(
  (ref) => ({required maquina, required nota}) => ref.read(repositorioApiProvider).escribirBitacora(maquina: maquina, accion: nota),
);

/// Descarga el informe de una Máquina siempre desde el servidor (sin caché), para el botón de descargar.
final descargarInformeProvider = Provider<Future<String> Function(int maquinaId)>(
  (ref) => (maquinaId) => ref.read(repositorioApiProvider).informe(maquinaId),
);
