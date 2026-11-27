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

void main() {
  test('el enviador usa POST /api/v1/paros/ (no el esquema 501) y devuelve un resultado por UUID', () async {
    final rutas = <String>[];
    final cuerpos = <Map<String, dynamic>>[];
    final tokens = AlmacenEnMemoria()..guardar(acceso: 'acceso', refresco: 'r');
    final api = ClienteApi(
      base: 'https://proxy:8443', tokens: tokens,
      alVencerSesion: () {}, alCambiarConexion: (_) {},
      cliente: MockClient((req) async {
        rutas.add(req.url.path);
        final cuerpo = jsonDecode(req.body) as Map<String, dynamic>;
        cuerpos.add(cuerpo);
        final duplicado = cuerpo['uuid_cliente'] == 'u-2';
        return h.Response(jsonEncode({'id': 1, 'duplicado': duplicado}),
            duplicado ? 200 : 201, headers: {'content-type': 'application/json'});
      }),
    );

    final resultado = await EnviadorApi(api).enviar([paro('u-1'), paro('u-2')]);

    expect(rutas, ['/api/v1/paros/', '/api/v1/paros/']);
    expect(cuerpos.first['maquina'], 7);
    expect(cuerpos.first['tipo'], 'no_planificado');
    expect(cuerpos.map((c) => c['uuid_cliente']), ['u-1', 'u-2']);
    expect(resultado, {'u-1': ResultadoDelServidor.creado, 'u-2': ResultadoDelServidor.duplicado});
  });
}
