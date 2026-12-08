import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/repositorio_api.dart';

/// Informe técnico Markdown de una Máquina (RF-22). Por máquina; se invalida al añadir una nota.
final informeProvider = FutureProvider.family<String, int>(
  (ref, id) => ref.watch(repositorioApiProvider).informe(id),
);
