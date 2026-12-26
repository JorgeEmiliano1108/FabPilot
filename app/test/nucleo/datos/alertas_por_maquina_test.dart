// Rendimiento R2: se piden solo las alertas de una Máquina. Un servidor sin actualizar ignora el filtro:
// la app no debe mostrar alertas de otra Máquina por eso.
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';

void main() {
  test('alertas(maquinaId) pide solo esa máquina y descarta las ajenas', () async {
    final consultas = <String>[];
    final repo = RepositorioApi(ClienteApi(
      base: 'https://proxy:8443',
      tokens: AlmacenEnMemoria(),
      alVencerSesion: () {},
      alCambiarConexion: (_) {},
      cliente: MockClient((p) async {
        consultas.add(p.url.query);
        return h.Response('{"results":[{"id":1,"maquina":7,"puntaje":"0.80","umbral":"0.70","creada_en":"2026-12-01T10:00:00Z"},{"id":2,"maquina":9,"puntaje":"0.80","umbral":"0.70","creada_en":"2026-12-01T10:00:00Z"}]}', 200);
      }),
    ));

    final alertas = await repo.alertas(maquinaId: 7);

    expect(consultas, ['maquina_id=7']);
    expect([for (final a in alertas) a.id], [1]);
  });
}
