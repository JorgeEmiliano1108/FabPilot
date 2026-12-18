import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Borradores de la PYME (RF-08, RF-09). El Asistente los propone; R-01 decide.
final borradoresProvider = FutureProvider<List<BorradorItem>>(
  (ref) => ref.watch(repositorioApiProvider).borradores(),
);

/// Acciones sobre un Borrador. La página no habla con el repositorio de datos (DT-106): pasa por aquí.
/// El pago es de prueba (Stripe en sandbox, ADR 0046): solo se prepara tras la aprobación.
class AccionesDeBorradores {
  AccionesDeBorradores(this._ref);
  final Ref _ref;

  Future<PagoDePruebaItem> crearPagoDePrueba(int borradorId) => _ref.read(repositorioApiProvider).crearPagoDePrueba(borradorId);

  Future<void> enviarFeedback({required String tipo, required int referenciaId, required String valor}) =>
      _ref.read(repositorioApiProvider).enviarFeedback(tipo: tipo, referenciaId: referenciaId, valor: valor);

  Future<void> decidir(int id, {required bool aprobar}) => _ref.read(repositorioApiProvider).decidirBorrador(id, aprobar: aprobar);
}

final accionesDeBorradoresProvider = Provider((ref) => AccionesDeBorradores(ref));
