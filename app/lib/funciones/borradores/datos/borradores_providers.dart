import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Borradores de la PYME (RF-08, RF-09). El Asistente los propone; R-01 decide.
final borradoresProvider = FutureProvider<List<BorradorItem>>(
  (ref) => ref.watch(repositorioApiProvider).borradores(),
);
