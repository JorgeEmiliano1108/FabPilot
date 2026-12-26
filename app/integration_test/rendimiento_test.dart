// Fotogramas al desplazar Paros y Hoy con 500 registros. Solo tiene sentido en un teléfono y en modo profile:
// flutter drive --profile --no-dds --keep-app-running --driver=test_driver/rendimiento.dart \
//   --target=integration_test/rendimiento_test.dart -d <teléfono>
// CUIDADO: sin `--keep-app-running`, `flutter drive` desinstala al terminar la app con el applicationId del
// proyecto y borra sus datos (así se perdió una instalación el 2026-12-25). Úsalo en un teléfono sin datos que conservar.
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

import '../test/ayudas.dart';

const _filas = 500;

class _RepoCargado extends RepositorioVacio {
  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async => PaginaDeParos(total: _filas, items: [
        for (var i = 0; i < _filas; i++)
          ParoItem(id: i, maquinaId: 7, inicio: DateTime.utc(2026, 12, 1, 10), fin: DateTime.utc(2026, 12, 1, 11),
              tipo: 'no_planificado', causa: 'Paro de prueba $i'),
      ]);

  @override
  Future<ColaDeHoy> hoy() async => ColaDeHoy(
        decision: const GrupoDeHoy(items: []),
        operacion: GrupoDeHoy(items: [
          for (var i = 0; i < _filas; i++)
            ItemDeHoy(tipo: 'paro', id: i, maquinaId: 7, maquinaNombre: 'Torno CNC 03', titulo: 'Paro $i',
                detalle: 'Detalle de prueba', estado: 'abierto', creado: '2026-12-01T10:00:00Z'),
        ]),
        analisis: const GrupoDeHoy(items: []),
      );
}

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  for (final (ruta, nombre) in [('/paros', 'paros'), ('/hoy', 'hoy')]) {
    testWidgets('fotogramas al desplazar $nombre', (t) async {
      // Sin `montar`: ese fija tamaño y densidad, y aquí se mide la pantalla real del teléfono.
      final c = ProviderContainer(retry: (_, _) => null, overrides: [
        repositorioLocalProvider.overrideWith((ref) async => null),
        repositorioApiProvider.overrideWithValue(_RepoCargado()),
        servicioDeAutenticacionProvider.overrideWithValue(ServicioFalso()),
      ]);
      addTearDown(c.dispose);
      c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'Prueba', nombrePyme: pyme);
      await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
      await t.pumpAndSettle();
      GoRouterAyuda.de(t).go(ruta);
      await t.pumpAndSettle();
      final lista = find.byType(Scrollable).first;
      await binding.watchPerformance(() async {
        for (var i = 0; i < 8; i++) {
          await t.fling(lista, const Offset(0, -600), 3000);
          await t.pumpAndSettle();
        }
      }, reportKey: nombre);
    },
        // `watchPerformance` necesita el servicio de la VM de `flutter drive --profile`; con `flutter test` no existe.
        skip: !kProfileMode);
  }
}
