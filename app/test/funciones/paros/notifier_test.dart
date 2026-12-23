import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/paros_notifier.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';

import '../../ayudas.dart';

class _Repo extends RepositorioVacio {
  final hechas = <String>[];

  @override
  Future<void> crearParo({
    required int maquina,
    required DateTime inicio,
    DateTime? fin,
    required String tipo,
    required String causa,
    String? uuidCliente,
  }) async =>
      hechas.add('crear');

  @override
  Future<ParoItem> cerrarParo(int id, DateTime fin) async => _paro(id, 'cerrar');

  @override
  Future<ParoItem> revisarParo(int id) async => _paro(id, 'revisar');

  ParoItem _paro(int id, String operacion) {
    hechas.add(operacion);
    return ParoItem(id: id, maquinaId: 9, inicio: DateTime(2026, 12, 22), tipo: 'planificado', causa: 'Ajuste');
  }
}

void main() {
  final ahora = DateTime(2026, 12, 22);
  final operaciones = <String, Future<void> Function(ParosNotifier)>{
    'crear': (n) => n.crear(maquina: 9, inicio: ahora, tipo: 'planificado', causa: 'Ajuste'),
    'cerrar': (n) => n.cerrar(1, ahora),
    'revisar': (n) => n.revisar(1),
  };

  // Visto en el teléfono: el servidor respondía 201 y la app decía «No pudimos guardar».
  for (final MapEntry(key: nombre, value: operar) in operaciones.entries) {
    test('$nombre un paro que el servidor acepta termina sin error y vuelve a leer', () async {
      final repo = _Repo();
      final contenedor = ProviderContainer(overrides: [repositorioApiProvider.overrideWithValue(repo)]);
      addTearDown(contenedor.dispose);
      contenedor.listen(parosProvider, (_, _) {});
      final antes = await contenedor.read(parosProvider.future);

      await operar(contenedor.read(parosProvider.notifier));

      expect(repo.hechas, [nombre]);
      expect(await contenedor.read(parosProvider.future), isNot(same(antes)));
    });
  }
}
