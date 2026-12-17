import 'dart:convert';
import 'dart:developer' as developer;

/// Registro estructurado de la app: una línea JSON por evento, legible con `adb logcat` o `flutter logs`.
///
/// Nunca recibe cuerpos de petición, tokens ni datos personales: solo evento, capa, ruta, estado,
/// milisegundos, identificador de petición y motivo del fallo. Las claves son las mismas del proxy
/// y de los servicios (`ts`, `nivel`, `evento`, `request_id`) para poder correlacionar la sesión.
class Registro {
  Registro({void Function(String linea)? salida}) : _salida = salida ?? _porDefecto;

  final void Function(String linea) _salida;

  static void _porDefecto(String linea) => developer.log(linea, name: 'fabpilot');

  void evento(String evento, {String? capa, String? ruta, int? estado, int? ms, String? id,
    String? motivo, String nivel = 'INFO'}) {
    _salida(jsonEncode({
      'ts': DateTime.now().toUtc().toIso8601String(),
      'nivel': nivel,
      'logger': 'app',
      'evento': evento,
      'capa': ?capa,
      'ruta': ?ruta,
      'estado': ?estado,
      'ms': ?ms,
      'request_id': ?id,
      'motivo': ?motivo,
    }));
  }
}
