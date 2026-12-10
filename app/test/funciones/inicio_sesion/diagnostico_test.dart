// Diagnóstico de acceso (P1): lo que la app puede contar SIN logs ni ADB, para que un tester remoto
// mande una captura útil. Probamos comportamiento: se registra el último error y la prueba de conexión
// distingue servidor sano, sin ruta de red y build mal configurada.
import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/funciones/inicio_sesion/datos/diagnostico.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

ClienteApi clienteQueResponde(Future<h.Response> Function(h.Request) respuesta) => ClienteApi(
      base: 'https://proxy:8443',
      tokens: AlmacenEnMemoria(),
      alVencerSesion: () {},
      alCambiarConexion: (_) {},
      cliente: MockClient(respuesta),
    );

void main() {
  test('registra el último error para mostrarlo en el informe', () {
    final c = ProviderContainer();
    addTearDown(c.dispose);
    c.read(diagnosticoProvider.notifier).registrarError(StateError('sin configurar'));
    expect(c.read(diagnosticoProvider).ultimoError, isA<StateError>());
  });

  test('el informe se descarta cuando cambia la sesión: no sobrevive al acceso ni al cierre', () {
    final c = ProviderContainer();
    addTearDown(c.dispose);
    c.read(diagnosticoProvider.notifier).registrarError(StateError('sin configurar'));
    expect(c.read(diagnosticoProvider).ultimoError, isNotNull);
    c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'Ana', nombrePyme: 'PYME');
    expect(c.read(diagnosticoProvider).ultimoError, isNull);
    c.read(diagnosticoProvider.notifier).registrarError(StateError('otra vez'));
    c.read(sesionProvider.notifier).cerrar();
    expect(c.read(diagnosticoProvider).ultimoError, isNull);
  });

  test('hostDelServidor deja solo el host: sin esquema ni puerto', () {
    expect(hostDelServidor('https://proxy:8443'), 'proxy');
    expect(hostDelServidor('https://10.0.2.2:8443'), '10.0.2.2');
    expect(hostDelServidor(''), '');
    expect(hostDelServidor('no es una url'), '');
  });

  test('probar conexión: mide la respuesta de /api/v1/salud sin credenciales', () async {
    final c = ProviderContainer(overrides: [
      clienteApiProvider.overrideWithValue(clienteQueResponde((r) async {
        expect(r.url.toString(), 'https://proxy:8443/api/v1/salud');
        return h.Response('{"estado":"ok"}', 200);
      })),
    ]);
    addTearDown(c.dispose);
    await c.read(diagnosticoProvider.notifier).probarConexion();
    final prueba = c.read(diagnosticoProvider).prueba!;
    expect(prueba.exito, isTrue);
    expect(prueba.latencia, isNotNull);
  });

  test('probar conexión: un fallo de red queda registrado como tal', () async {
    final c = ProviderContainer(overrides: [
      clienteApiProvider.overrideWithValue(clienteQueResponde((_) async => throw const SocketException('sin ruta'))),
    ]);
    addTearDown(c.dispose);
    await c.read(diagnosticoProvider.notifier).probarConexion();
    expect(c.read(diagnosticoProvider).prueba!.error, isA<SinConexion>());
  });

  test('probar conexión: una build sin API_URL se informa como configuración, no como red', () async {
    final c = ProviderContainer(overrides: [
      clienteApiProvider.overrideWith((ref) => throw StateError('API_URL vacía')),
    ]);
    addTearDown(c.dispose);
    await c.read(diagnosticoProvider.notifier).probarConexion();
    expect(c.read(diagnosticoProvider).prueba!.error, isA<StateError>());
  });
}
