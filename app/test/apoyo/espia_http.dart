import 'dart:convert';

import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';

/// Una petición que la app envió de verdad, capturada en la frontera HTTP.
class PeticionRegistrada {
  PeticionRegistrada({
    required this.metodo,
    required this.ruta,
    required this.cuerpo,
    required this.cabeceras,
  });

  final String metodo;
  final String ruta;
  final String cuerpo;
  final Map<String, String> cabeceras;

  Map<String, dynamic> get json => jsonDecode(cuerpo) as Map<String, dynamic>;
}

/// Espía de la frontera HTTP: responde por guion y guarda lo que sale.
///
/// Se usa en lugar de doblar el repositorio cuando lo que importa es el **cuerpo serializado**:
/// un doble del repositorio vería los argumentos, no el JSON que viaja a C-03. El cliente real
/// (`ClienteApi` y `RepositorioApi`) sigue en el camino, así que un cambio de contrato se nota.
class EspiaHttp {
  EspiaHttp({this.respuestas = const {}});

  /// Clave `"MÉTODO /ruta"`; la ruta no lleva consulta.
  final Map<String, (int, Object?)> respuestas;
  final peticiones = <PeticionRegistrada>[];

  late final MockClient cliente = MockClient((peticion) async {
    peticiones.add(
      PeticionRegistrada(
        metodo: peticion.method,
        ruta: peticion.url.path,
        cuerpo: peticion.body,
        cabeceras: peticion.headers,
      ),
    );
    final (estado, cuerpo) =
        respuestas['${peticion.method} ${peticion.url.path}'] ??
        (200, const <String, Object?>{});
    return h.Response(
      jsonEncode(cuerpo),
      estado,
      headers: const {'content-type': 'application/json'},
    );
  });

  /// Cliente API con el espía dentro. La base es HTTPS válida para que `ClienteApi` no falle cerrado.
  ClienteApi clienteApi({String base = 'https://proxy:8443'}) => ClienteApi(
    base: base,
    tokens: AlmacenEnMemoria(),
    alVencerSesion: () {},
    alCambiarConexion: (_) {},
    cliente: cliente,
  );

  PeticionRegistrada? ultima(String metodo, String ruta) {
    for (final p in peticiones.reversed) {
      if (p.metodo == metodo && p.ruta == ruta) return p;
    }
    return null;
  }
}
