import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Logs del sistema para el Administrador, filtrables por nivel y texto.
final logsDelSistemaProvider = FutureProvider.family<List<LogDeSistema>, ({String? nivel, String texto})>(
  (ref, filtro) => ref.watch(repositorioApiProvider).logsDelSistema(nivel: filtro.nivel, texto: filtro.texto),
);
