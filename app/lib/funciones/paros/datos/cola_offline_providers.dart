import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/red/cliente_api.dart';
import '../dominio/paro_local.dart';
import '../dominio/puertos.dart';
import 'enviador_api.dart';
import 'repositorio_local_provider.dart';

/// Paros guardados en el teléfono que aún no llegaron al servidor
/// (pendientes de envío o con error). En web no hay base local: lista vacía.
final parosPendientesProvider = FutureProvider<List<ParoLocal>>((ref) async {
  final repo = await ref.watch(repositorioLocalProvider.future);
  if (repo == null) return const [];
  return repo.porEnviar();
});

/// Puerto de envío: en producción habla con C-03; en pruebas se sustituye por un falso.
final enviadorDeParosProvider = Provider<EnviadorDeParos>(
  (ref) => EnviadorApi(ref.watch(clienteApiProvider)),
);
