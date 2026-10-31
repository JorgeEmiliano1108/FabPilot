import '../../../nucleo/red/cliente_api.dart';
import '../dominio/paro_local.dart';
import '../dominio/puertos.dart';

/// Envía por el cliente único hacia /api (RNF-01). Contrato PROPUESTO; hoy C-03 responde 501 (esqueleto), lo que deja el paro en «Error de envío».
class EnviadorApi implements EnviadorDeParos {
  EnviadorApi(this._api);
  final ClienteApi _api;

  @override
  Future<Map<String, ResultadoDelServidor>> enviar(List<ParoLocal> lote) async {
    final r = await _api.post('/api/v1/paros/sincronizar/', {'paros': [for (final p in lote) p.aJson()]});
    final salida = <String, ResultadoDelServidor>{};
    for (final x in (r['resultados'] as List? ?? const [])) {
      final estado = switch (x['estado']) { 'creado' => ResultadoDelServidor.creado, 'duplicado' => ResultadoDelServidor.duplicado, 'revision' => ResultadoDelServidor.aRevision, _ => null };
      if (estado != null) salida[x['uuid_cliente'] as String] = estado;
    }
    return salida;
  }
}
