import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Bitácora de la PYME, filtrable por Máquina y tipo (RF-11, RF-20).
final bitacoraProvider =
    FutureProvider.family<
      List<EntradaBitacoraItem>,
      ({int? maquinaId, String? tipo})
    >(
      (ref, filtro) => ref
          .watch(repositorioApiProvider)
          .bitacora(maquinaId: filtro.maquinaId, tipo: filtro.tipo),
    );

/// Escritura de la Bitácora. La página no habla con el repositorio de datos (DT-106): pasa por aquí.
final escribirBitacoraProvider = Provider<Future<void> Function({required int maquina, required String accion})>(
  (ref) => ({required maquina, required accion}) =>
      ref.read(repositorioApiProvider).escribirBitacora(maquina: maquina, accion: accion),
);
