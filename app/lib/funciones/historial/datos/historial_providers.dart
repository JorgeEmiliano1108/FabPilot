import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Siguiente página de Paros de una Máquina, a partir de `offset`. La página no habla con el repositorio de datos (DT-106).
final parosSiguientesProvider = Provider<Future<PaginaDeParos> Function({required int? maquinaId, required int offset})>(
  (ref) => ({required maquinaId, required offset}) =>
      ref.read(repositorioApiProvider).parosPaginados(maquinaId: maquinaId, offset: offset),
);
