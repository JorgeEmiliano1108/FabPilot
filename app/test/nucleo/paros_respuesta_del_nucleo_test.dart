// El cuerpo es el que escribe `ParoSerializador` en C-03: la máquina viaja como `maquina`.
// Visto en el teléfono: el servidor cerraba el paro (200) y la app decía que no, sin releer la lista.
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';

const _cuerpo = '{"id": 2, "uuid_cliente": "0b0f6c52-3a53-4d0e-9d3b-0f1f3f1b2a11", "maquina": 9, '
    '"inicio": "2026-12-22T20:26:00Z", "fin": "2026-12-22T20:28:00Z", "tipo": "no_planificado", '
    '"causa": "Fuga", "requiere_revision": false}';

void main() {
  final repo = RepositorioApi(ClienteApi(
    base: 'https://proxy:8443',
    tokens: AlmacenEnMemoria(),
    alVencerSesion: () {},
    alCambiarConexion: (_) {},
    cliente: MockClient((_) async => h.Response(_cuerpo, 200, headers: {'content-type': 'application/json'})),
  ));

  test('cerrar un paro acepta la respuesta del núcleo', () {
    expect(repo.cerrarParo(2, DateTime.utc(2026, 12, 22, 20, 28)), completes);
  });

  test('revisar un paro acepta la respuesta del núcleo', () {
    expect(repo.revisarParo(2), completes);
  });

  test('consultar un paro (evidencia de una Alerta) lee su máquina', () async {
    expect((await repo.paro(2)).maquinaId, 9);
  });
}
