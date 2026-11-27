import '../../../nucleo/red/cliente_api.dart';
import '../dominio/paro_local.dart';
import '../dominio/puertos.dart';

/// Envía cada Paro por el cliente único hacia `POST /api/v1/paros/` (RNF-01).
///
/// RF-13 queda fuera del MVP: no hay endpoint de sincronización en C-03. El dominio
/// local (UUID, reintentos, estados) se conserva; en línea cada paro se crea con su
/// propio UUID, así que un reintento no duplica (el servidor valida `uuid_cliente`).
class EnviadorApi implements EnviadorDeParos {
  EnviadorApi(this._api);
  final ClienteApi _api;

  @override
  Future<Map<String, ResultadoDelServidor>> enviar(List<ParoLocal> lote) async {
    final salida = <String, ResultadoDelServidor>{};
    for (final p in lote) {
      final cuerpo = p.aJson();
      final r = await _api.post('/api/v1/paros/', {
        'uuid_cliente': cuerpo['uuid_cliente'],
        'maquina': cuerpo['maquina_id'],
        'inicio': cuerpo['inicio'],
        'fin': cuerpo['fin'],
        'tipo': cuerpo['tipo'],
        'causa': cuerpo['causa'],
      });
      salida[p.uuid] = r is Map && r['duplicado'] == true
          ? ResultadoDelServidor.duplicado
          : ResultadoDelServidor.creado;
    }
    return salida;
  }
}
