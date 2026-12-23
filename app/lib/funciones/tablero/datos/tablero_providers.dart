import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/repositorio_api.dart';

/// RF-10 (P6): indicadores del mes para R-04. Los números vienen de C-03; sin datos no se inventan ceros.
final tableroProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).tablero());
