import '../../nucleo/red/cliente_api.dart';
import '../../nucleo/demo/modelos.dart';

/// Contrato de lectura/escritura de la demo. La app no conoce más endpoints que estos.
abstract class ApiDemo {
  Future<List<MaquinaDemo>> maquinas();
  Future<List<ParoDemo>> paros();
  Future<AlertaDemo> alerta(int id);
  Future<List<BorradorDemo>> borradores();
  Future<BorradorDemo> borrador(int id);
  Future<BorradorDemo> decidir(int id, {required bool aprobar, String? motivo});
  Future<TableroDemo> tablero({int? maquina, String? mes});
}

Map<String, dynamic> _mapa(dynamic v) => Map<String, dynamic>.from(v as Map);

/// Las listas de C-03 pagan paginadas (DT-64): `results` es la página, `count` el total.
List<dynamic> _lista(dynamic v) {
  final m = _mapa(v);
  return (m['results'] as List?) ?? const [];
}

class ApiDemoReal implements ApiDemo {
  ApiDemoReal(this._api);
  final ClienteApi _api;

  @override
  Future<List<MaquinaDemo>> maquinas() async =>
      [for (final m in _lista(await _api.get('/api/v1/maquinas/'))) MaquinaDemo.desdeJson(_mapa(m))];

  @override
  Future<List<ParoDemo>> paros() async =>
      [for (final p in _lista(await _api.get('/api/v1/paros/'))) ParoDemo.desdeJson(_mapa(p))];

  @override
  Future<AlertaDemo> alerta(int id) async => AlertaDemo.desdeJson(_mapa(await _api.get('/api/v1/alertas/$id/')));

  @override
  Future<List<BorradorDemo>> borradores() async =>
      [for (final b in _lista(await _api.get('/api/v1/borradores/'))) BorradorDemo.desdeJson(_mapa(b))];

  @override
  Future<BorradorDemo> borrador(int id) async => BorradorDemo.desdeJson(_mapa(await _api.get('/api/v1/borradores/$id/')));

  @override
  Future<BorradorDemo> decidir(int id, {required bool aprobar, String? motivo}) async => BorradorDemo.desdeJson(
      _mapa(await _api.post('/api/v1/borradores/$id/${aprobar ? 'aprobar' : 'rechazar'}/',
          motivo == null ? const <String, dynamic>{} : <String, dynamic>{'motivo': motivo})));

  @override
  Future<TableroDemo> tablero({int? maquina, String? mes}) async {
    final consulta = <String>[
      if (maquina != null) 'maquina=$maquina',
      if (mes != null && mes.isNotEmpty) 'mes=$mes',
    ].join('&');
    final ruta = consulta.isEmpty ? '/api/v1/tablero/' : '/api/v1/tablero/?$consulta';
    return TableroDemo.desdeJson(_mapa(await _api.get(ruta)));
  }
}
