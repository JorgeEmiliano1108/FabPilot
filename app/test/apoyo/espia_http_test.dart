// El espía de red es la frontera del sistema: la app habla HTTP real (en proceso) y la prueba
// mira el cuerpo que sale. Así el contrato se verifica donde se serializa, no en un doble del
// repositorio que podría mentir.
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';

import 'espia_http.dart';

void main() {
  test('el espía registra el cuerpo y responde por guion', () async {
    final espia = EspiaHttp(
      respuestas: {
        'POST /api/v1/paros/': (201, const {'id': 7}),
      },
    );
    final repo = RepositorioApi(espia.clienteApi());

    await repo.crearParo(
      maquina: 7,
      inicio: DateTime.utc(2026, 12, 10, 10),
      tipo: 'no_planificado',
      causa: 'Ruido en husillo',
      uuidCliente: 'u-1',
    );

    expect(espia.peticiones, hasLength(1));
    final peticion = espia.peticiones.single;
    expect(peticion.metodo, 'POST');
    expect(peticion.ruta, '/api/v1/paros/');
    final cuerpo = jsonDecode(peticion.cuerpo) as Map<String, dynamic>;
    expect(cuerpo['maquina'], 7);
    expect(cuerpo['tipo'], 'no_planificado');
    expect(cuerpo['causa'], 'Ruido en husillo');
    expect(cuerpo['uuid_cliente'], 'u-1');
    expect(
      cuerpo['inicio'],
      '2026-12-10T10:00:00.000Z',
      reason: 'el contrato viaja en UTC',
    );
    expect(
      cuerpo.containsKey('fin'),
      isTrue,
      reason: 'fin nulo explícito: paro abierto',
    );
    expect(cuerpo['fin'], isNull);
  });

  test('el espía devuelve el estado y el cuerpo configurados', () async {
    final espia = EspiaHttp(
      respuestas: {
        'GET /api/v1/paros/': (200, const {'paros': <Object?>[], 'total': 0}),
      },
    );
    final repo = RepositorioApi(espia.clienteApi());

    final pagina = await repo.parosPaginados(limite: 20, offset: 0);
    expect(pagina.items, isEmpty);
    expect(pagina.total, 0);
  });
}
