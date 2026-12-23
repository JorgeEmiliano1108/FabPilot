// Restauración de sesión al reiniciar: usa el refresh guardado, falla cerrada y no
// borra los tokens si solo falta la red.
import 'dart:io' show SocketException;

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/rutas_de_auth.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/restauracion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

ProviderContainer _contenedor(AlmacenDeTokens tokens, MockClient http) {
  final cliente = ClienteApi(
    base: 'https://proxy:8443', tokens: tokens, alVencerSesion: () {}, alCambiarConexion: (_) {},
    cliente: http,
  );
  return ProviderContainer(retry: (_, _) => null, overrides: [
    almacenDeTokensProvider.overrideWithValue(tokens),
    clienteApiProvider.overrideWithValue(cliente),
  ]);
}

h.Response _json(String cuerpo, [int estado = 200]) =>
    h.Response(cuerpo, estado, headers: {'content-type': 'application/json'});

void main() {
  test('restaura rol, nombre, PYME y correo desde el refresh guardado', () async {
    final tokens = AlmacenEnMemoria();
    await tokens.guardar(acceso: 'viejo', refresco: 'r', correo: 'laura@pyme.mx');
    final c = _contenedor(tokens, MockClient((p) async {
      if (p.url.path == RutasDeAuth.refresco) return _json('{"access":"acceso-2","refresh":"refresco-2"}');
      if (p.url.path == RutasDeAuth.perfil) return _json('{"nombre":"Laura Ríos","rol":"R-04","pyme":"Metalmecánica"}');
      return _json('{}', 404);
    }));
    addTearDown(c.dispose);

    await c.read(restauracionDeSesionProvider).restaurar();

    final sesion = c.read(sesionProvider);
    expect(sesion.rol, Rol.r04);
    expect(sesion.estado, EstadoSesion.activa);
    expect(sesion.nombre, 'Laura Ríos');
    expect(sesion.nombrePyme, 'Metalmecánica');
    expect(sesion.correo, 'laura@pyme.mx');
    expect(await tokens.leerAcceso(), 'acceso-2');
  });

  test('un refresh rechazado borra los tokens y no inicia sesión', () async {
    final tokens = AlmacenEnMemoria();
    await tokens.guardar(acceso: 'viejo', refresco: 'r', correo: 'laura@pyme.mx');
    final c = _contenedor(tokens, MockClient((_) async => _json('{"detalle":"inválido"}', 401)));
    addTearDown(c.dispose);

    await c.read(restauracionDeSesionProvider).restaurar();

    expect(c.read(sesionProvider).autenticada, isFalse);
    expect(await tokens.leerRefresco(), isNull);
    expect(await tokens.leerCorreo(), isNull);
  });

  test('sin red conserva los tokens para reintentar', () async {
    final tokens = AlmacenEnMemoria();
    await tokens.guardar(acceso: 'viejo', refresco: 'r', correo: 'laura@pyme.mx');
    final c = _contenedor(tokens, MockClient((_) async => throw const SocketException('sin red')));
    addTearDown(c.dispose);

    await c.read(restauracionDeSesionProvider).restaurar();

    expect(c.read(sesionProvider).autenticada, isFalse);
    expect(await tokens.leerRefresco(), 'r');
    expect(await tokens.leerCorreo(), 'laura@pyme.mx');
  });

  test('un 500 al refrescar conserva los tokens para reintentar', () async {
    final tokens = AlmacenEnMemoria();
    await tokens.guardar(acceso: 'viejo', refresco: 'r', correo: 'laura@pyme.mx');
    final c = _contenedor(tokens, MockClient((_) async => _json('{}', 500)));
    addTearDown(c.dispose);

    await c.read(restauracionDeSesionProvider).restaurar();

    expect(c.read(sesionProvider).autenticada, isFalse);
    expect(await tokens.leerRefresco(), 'r');
    expect(await tokens.leerCorreo(), 'laura@pyme.mx');
  });

  test('sin refresh guardado no llama a la red', () async {
    final tokens = AlmacenEnMemoria();
    final c = _contenedor(tokens, MockClient((_) async => throw StateError('no debía llamarse')));
    addTearDown(c.dispose);

    await c.read(restauracionDeSesionProvider).restaurar();

    expect(c.read(sesionProvider).autenticada, isFalse);
  });
}
