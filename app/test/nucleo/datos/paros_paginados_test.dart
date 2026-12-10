// RF-21 / DT-64: la app lee la página real de C-03 (`{total, offset, limite, paros}`) y pide
// límite y desplazamiento. Sin esto, la primera página parecía el historial completo.
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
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

const _paroJson =
    '{"id": 3, "maquina_id": 7, "inicio": "2026-12-09T08:00:00Z", "fin": null, "tipo": "no_planificado", "causa": "Atasco en husillo"}';

void main() {
  test('parosPaginados pide límite y desplazamiento y lee total y filas', () async {
    final urls = <String>[];
    final repo = repositorioCon(MockClient((p) async {
      urls.add(p.url.toString());
      return h.Response(
        '{"total": 250, "offset": 100, "limite": 100, "paros": [$_paroJson]}',
        200,
        headers: {'content-type': 'application/json'},
      );
    }));

    final pagina = await repo.parosPaginados(maquinaId: 7, limite: 100, offset: 100);

    expect(urls.single, contains('/api/v1/paros/'));
    expect(urls.single, contains('limite=100'));
    expect(urls.single, contains('offset=100'));
    expect(urls.single, contains('maquina_id=7'));
    expect(pagina.total, 250);
    expect(pagina.offset, 100);
    expect(pagina.items.single.causa, 'Atasco en husillo');
    expect(pagina.hayMas, isTrue, reason: 'cargados 101 de 250');
  });

  test('una respuesta sin total no promete más páginas', () async {
    final repo = repositorioCon(MockClient((_) async => h.Response(
          '{"paros": [$_paroJson]}',
          200,
          headers: {'content-type': 'application/json'},
        )));
    final pagina = await repo.parosPaginados();
    expect(pagina.total, 1);
    expect(pagina.hayMas, isFalse);
  });

  test('hayMas no se fía de una página vacía: evita un «Cargar más» infinito', () async {
    final repo = repositorioCon(MockClient((_) async => h.Response(
          '{"total": 250, "offset": 250, "limite": 100, "paros": []}',
          200,
          headers: {'content-type': 'application/json'},
        )));
    final pagina = await repo.parosPaginados(offset: 250);
    expect(pagina.hayMas, isFalse);
  });
}
