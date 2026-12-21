import '../../../nucleo/red/cliente_api.dart';
import '../dominio/paro_local.dart';
import '../dominio/puertos.dart';

/// RF-13: envía TODO el pendiente en un solo lote a `POST /api/v1/paros/sincronizar/` (Matriz §3.3).
/// El UUID viaja en cada paro: reenviar el lote no duplica, y el servidor prevalece. Si una respuesta
/// no trae un resultado por UUID, falla cerrado para que el paro siga pendiente en vez de perderse.
class EnviadorApi implements EnviadorDeParos {
  EnviadorApi(this._api, {this.ahora = DateTime.now});
  final ClienteApi _api;
  final DateTime Function() ahora;

  @override
  Future<Map<String, ResultadoDelServidor>> enviar(List<ParoLocal> lote) async {
    if (lote.isEmpty) return {};
    final respuesta = await _api.post('/api/v1/paros/sincronizar/', {
      'paros': [for (final p in lote) p.aJson()],
      // DT-121: con la hora de envío el servidor mide el desfase del reloj; la espera en la cola no cuenta.
      'enviado_en': ahora().toUtc().toIso8601String(),
    });
    final resultados = respuesta is Map ? respuesta['resultados'] : null;
    if (resultados is! List) {
      throw StateError('El servidor no devolvió resultados de sincronización.');
    }
    final porUuid = <String, String>{};
    for (final r in resultados) {
      if (r is Map && r['uuid_cliente'] is String && r['estado'] is String) {
        porUuid[r['uuid_cliente'] as String] = r['estado'] as String;
      }
    }
    final salida = <String, ResultadoDelServidor>{};
    for (final p in lote) {
      final estado = porUuid[p.uuid];
      if (estado == null) {
        throw StateError('El servidor no respondió por el paro ${p.uuid}.');
      }
      salida[p.uuid] = switch (estado) {
        'creado' => ResultadoDelServidor.creado,
        'duplicado' => ResultadoDelServidor.duplicado,
        // `revision` y `error` NO son un éxito: el servidor no guardó el paro y hay que revisarlo.
        'revision' || 'error' => ResultadoDelServidor.aRevision,
        _ => ResultadoDelServidor.aRevision,
      };
    }
    return salida;
  }
}
