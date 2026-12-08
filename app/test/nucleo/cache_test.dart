import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/async.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/cache.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/estado_de_pantalla.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart' as api;
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

void main() {
  test('la caché guarda, lee y se limpia', () {
    final cache = CacheDeLecturas();
    cache.guardar('x', [1, 2], cuando: DateTime(2026, 12, 8));
    final guardado = cache.leer('x');
    expect(guardado!.$1, [1, 2]);
    expect(guardado.$2, DateTime(2026, 12, 8));
    cache.limpiar();
    expect(cache.leer('x'), isNull);
  });

  test(
    'la caché se limpia al cerrar sesión (una PYME no ve datos de otra)',
    () {
      final contenedor = ProviderContainer();
      addTearDown(contenedor.dispose);
      contenedor.read(cacheDeLecturasProvider).guardar('x', 1);
      contenedor
          .read(sesionProvider.notifier)
          .iniciar(rol: Rol.r01, nombre: 'a', nombrePyme: 'p');
      contenedor.read(sesionProvider.notifier).cerrar();
      expect(contenedor.read(cacheDeLecturasProvider).leer('x'), isNull);
    },
  );

  test('conCache relanza SinConexion con el último dato y su hora', () async {
    final cache = CacheDeLecturas()
      ..guardar('clave', 7, cuando: DateTime(2026, 12, 8, 10));
    final prueba = FutureProvider<int>(
      (ref) =>
          conCache(ref, 'clave', () async => throw const api.SinConexion()),
    );
    final contenedor = ProviderContainer(
      retry: (_, _) => null,
      overrides: [cacheDeLecturasProvider.overrideWithValue(cache)],
    );
    addTearDown(contenedor.dispose);
    final escucha = contenedor.listen(prueba, (_, _) {});
    addTearDown(escucha.close);

    await expectLater(
      contenedor.read(prueba.future),
      throwsA(
        isA<api.SinConexion>()
            .having((e) => e.guardados, 'guardados', 7)
            .having((e) => e.actualizadoEn, 'hora', DateTime(2026, 12, 8, 10)),
      ),
    );
  });

  test('un fallo sin conexión con datos guardados se pinta como SinConexion, no como Error', () {
    final estado = estadoDesdeAsync<List<int>>(
      AsyncValue<List<int>>.error(
        api.SinConexion([1, 2], DateTime(2026, 12, 8)),
        StackTrace.empty,
      ),
    );
    expect(estado, isA<SinConexion<List<int>>>());
    final sinConexion = estado as SinConexion<List<int>>;
    expect(sinConexion.guardados, [1, 2]);
    expect(sinConexion.actualizadoEn, DateTime(2026, 12, 8));
  });
}
