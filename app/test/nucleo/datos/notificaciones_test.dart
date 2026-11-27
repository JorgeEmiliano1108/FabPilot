// Contrato de RF-12: la app consume exactamente las tres rutas publicadas por C-01.
// Se prueba el seam HTTP con un cliente falso: nunca se abre red real.
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';

RepositorioApi repositorioCon(MockClient http) => RepositorioApi(ClienteApi(
      base: 'https://proxy:8443',
      tokens: AlmacenEnMemoria(),
      alVencerSesion: () {},
      alCambiarConexion: (_) {},
      cliente: http,
    ));

void main() {
  test('Notificacion.fromJson tolera campos ausentes y tipos inesperados', () {
    final n = Notificacion.fromJson(const <String, dynamic>{
      'id': '7',
      'tipo': 'alerta',
      'titulo': 'Riesgo alto',
      'cuerpo': 42,
      'leida': 'no',
      'creado': 'no-es-fecha',
    });
    expect(n.id, 7);
    expect(n.tipo, 'alerta');
    expect(n.titulo, 'Riesgo alto');
    expect(n.cuerpo, '42');
    expect(n.leida, isFalse);
    expect(n.creado, isA<DateTime>());
  });

  test('notificaciones() lee la lista y la convierte en modelos', () async {
    final peticiones = <String>[];
    final repo = repositorioCon(MockClient((p) async {
      peticiones.add('${p.method} ${p.url.path}');
      return h.Response(
        '[{"id":1,"tipo":"alerta","titulo":"Riesgo","cuerpo":"Revisa el husillo","leida":false,"creado":"2026-11-25T10:00:00Z"}]',
        200,
        headers: {'content-type': 'application/json'},
      );
    }));
    final lista = await repo.notificaciones();
    expect(peticiones, ['GET /api/v1/notificaciones/']);
    expect(lista, hasLength(1));
    expect(lista.first.titulo, 'Riesgo');
    expect(lista.first.cuerpo, 'Revisa el husillo');
    expect(lista.first.leida, isFalse);
    expect(lista.first.creado, DateTime.utc(2026, 11, 25, 10));
  });

  test('notificacionesSinLeer() lee la cantidad real del servidor', () async {
    final repo = repositorioCon(MockClient((p) async {
      expect(p.url.path, '/api/v1/notificaciones/sin-leer/');
      return h.Response('{"cantidad":2}', 200, headers: {'content-type': 'application/json'});
    }));
    expect(await repo.notificacionesSinLeer(), 2);
  });

  test('marcarNotificacionLeida(id) hace POST y devuelve la notificación actualizada', () async {
    final vistos = <(String, String, String)>[];
    final repo = repositorioCon(MockClient((p) async {
      vistos.add((p.method, p.url.path, p.body));
      return h.Response(
        '{"id":1,"tipo":"alerta","titulo":"Riesgo","cuerpo":"x","leida":true,"creado":"2026-11-25T10:00:00Z"}',
        200,
        headers: {'content-type': 'application/json'},
      );
    }));
    final n = await repo.marcarNotificacionLeida(1);
    expect(vistos, [('POST', '/api/v1/notificaciones/1/leer/', '{}')]);
    expect(n.leida, isTrue);
  });
}
