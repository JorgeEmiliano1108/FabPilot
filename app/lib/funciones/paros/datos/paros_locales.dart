import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../dominio/paro_local.dart';
import '../dominio/registrar_paro.dart';
import 'cola_offline_providers.dart';
import 'repositorio_local_provider.dart';

/// Registrar y cerrar paros en el teléfono (RF-13). Las páginas no abren la base ni refrescan la cola.
/// Ambas devuelven false si aquí no hay base local (web): no se guardó nada.
class ParosLocales {
  ParosLocales(this._ref);
  final Ref _ref;

  /// [inicio] y [uuid] son los del intento en línea: el reintento no duplica ni adelanta la hora.
  Future<bool> registrar({required int maquinaId, required TipoDeParo tipo, required String causa,
      required DateTime inicio, required String uuid}) async {
    final repo = await _ref.read(repositorioLocalProvider.future);
    if (repo == null) return false;
    await RegistrarParo(repo, ahora: () => inicio, generarUuid: () => uuid)(
        maquinaId: maquinaId, tipo: tipo, causa: causa, inicio: inicio);
    _ref.invalidate(parosPendientesProvider);
    return true;
  }

  Future<bool> cerrar(String uuid) async {
    final repo = await _ref.read(repositorioLocalProvider.future);
    if (repo == null) return false;
    await CerrarParoLocal(repo)(uuid);
    _ref.invalidate(parosPendientesProvider);
    return true;
  }
}

final parosLocalesProvider = Provider((ref) => ParosLocales(ref));
