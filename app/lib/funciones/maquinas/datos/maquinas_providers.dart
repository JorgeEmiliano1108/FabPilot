import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/repositorio_api.dart';

/// Dueño único del listado de Máquinas de la PYME (RF-02, RF-03).
/// Vive en `datos/`, no en la pantalla: Hoy, Hub, Paros, Historial, Bitácora e Informe
/// lo consumen sin acoplarse a la capa de presentación de Máquinas.
final panelProvider = FutureProvider(
  (ref) => ref.watch(repositorioApiProvider).panel(),
);
