import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/enviador_api.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/paro_local.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/puertos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';

ParoLocal paro(String uuid) => ParoLocal(
      uuid: uuid, maquinaId: 7, tipo: TipoDeParo.noPlanificado, causa: 'Ruido',
      inicio: DateTime.utc(2026, 11, 25, 10), capturedAt: DateTime.utc(2026, 11, 25, 10),
    );

ClienteApi apiDe(MockClient cliente) {
  final tokens = AlmacenEnMemoria()..guardar(acceso: 'acceso', refresco: 'r');
  return ClienteApi(
    base: 'https://proxy:8443', tokens: tokens,
    alVencerSesion: () {}, alCambiarConexion: (_) {},
    cliente: cliente,
  );
}

void main() {
  test('el enviador manda UN lote a /api/v1/paros/sincronizar/ con captured_at', () async {
    final rutas = <String>[];
    Map<String, dynamic>? cuerpo;
    final api = apiDe(MockClient((req) async {
      rutas.add(req.url.path);
      cuerpo = jsonDecode(req.body) as Map<String, dynamic>;
      return h.Response(jsonEncode({'resultados': [
        {'uuid_cliente': 'u-1', 'estado': 'creado', 'id': 1},
        {'uuid_cliente': 'u-2', 'estado': 'duplicado', 'id': 2},
      ]}), 200, headers: {'content-type': 'application/json'});
    }));

    final resultado = await EnviadorApi(api, ahora: () => DateTime.utc(2026, 11, 25, 18)).enviar([paro('u-1'), paro('u-2')]);

    // DT-121: la hora de ENVÍO, no la de captura, es la que mide el desfase del reloj.
    expect(cuerpo!['enviado_en'], '2026-11-25T18:00:00.000Z');
    expect(rutas, ['/api/v1/paros/sincronizar/']);
    final enviados = (cuerpo!['paros'] as List).cast<Map<String, dynamic>>();
    expect(enviados.map((p) => p['uuid_cliente']), ['u-1', 'u-2']);
    expect(enviados.first['captured_at'], isNotNull);
    expect(resultado, {'u-1': ResultadoDelServidor.creado, 'u-2': ResultadoDelServidor.duplicado});
  });

  test('revision y error vuelven como «a revisión»: el paro NO se da por sincronizado', () async {
    final api = apiDe(MockClient((_) async => h.Response(jsonEncode({'resultados': [
      {'uuid_cliente': 'u-1', 'estado': 'revision', 'detalle': 'reloj desfasado'},
      {'uuid_cliente': 'u-2', 'estado': 'error', 'detalle': 'máquina ajena'},
    ]}), 200, headers: {'content-type': 'application/json'})));

    final resultado = await EnviadorApi(api).enviar([paro('u-1'), paro('u-2')]);

    expect(resultado, {
      'u-1': ResultadoDelServidor.aRevision,
      'u-2': ResultadoDelServidor.aRevision,
    });
  });

  test('una respuesta sin resultados falla cerrado en vez de dar por enviado el lote', () async {
    final api = apiDe(MockClient((_) async => h.Response('{}', 200, headers: {'content-type': 'application/json'})));
    await expectLater(EnviadorApi(api).enviar([paro('u-1')]), throwsStateError);
  });
}
