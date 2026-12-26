// Render Free duerme tras 15 min. Un envío no se puede repetir a ciegas, así que primero se despierta el servidor
// con una lectura y después se envía una sola vez.
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';

void main() {
  var reloj = DateTime(2026, 12, 26, 10);
  var demora = const Duration(milliseconds: 80);
  final pedidas = <String>[];

  ClienteApi cliente() => ClienteApi(
        base: 'https://demo',
        tokens: AlmacenEnMemoria(),
        alVencerSesion: () {},
        alCambiarConexion: (_) {},
        despertarAntes: true,
        ahora: () => reloj,
        timeout: const Duration(milliseconds: 20),
        timeoutLargo: const Duration(milliseconds: 300),
        cliente: MockClient((p) async {
          pedidas.add('${p.method} ${p.url.path}');
          if (p.url.path == '/api/v1/salud') await Future<void>.delayed(demora);
          return h.Response('{}', 200);
        }),
      );

  setUp(() {
    pedidas.clear();
    demora = const Duration(milliseconds: 80);
  });

  test('el primer envío espera a que el servidor despierte y se manda una vez', () async {
    await cliente().post('/api/v1/paros/', {'causa': 'x'});

    expect(pedidas, ['GET /api/v1/salud', 'POST /api/v1/paros/']);
  });

  test('con una respuesta reciente envía sin preguntar; pasados 15 minutos vuelve a despertar', () async {
    final api = cliente();
    await api.get('/api/v1/hoy/');
    pedidas.clear();

    await api.patch('/api/v1/paros/1/cerrar/', {});
    expect(pedidas, ['PATCH /api/v1/paros/1/cerrar/']);

    reloj = reloj.add(const Duration(minutes: 15));
    pedidas.clear();
    await api.post('/api/v1/paros/', {});
    expect(pedidas, ['GET /api/v1/salud', 'POST /api/v1/paros/']);
  });

  test('si el servidor no despierta, no se envía nada', () async {
    demora = const Duration(milliseconds: 600);

    await expectLater(cliente().post('/api/v1/paros/', {}), throwsA(isA<TiempoAgotado>()));

    expect(pedidas, ['GET /api/v1/salud']);
  });
}
