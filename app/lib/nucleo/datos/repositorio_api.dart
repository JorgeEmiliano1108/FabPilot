import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../red/cliente_api.dart';
import 'modelos.dart';

/// Único repositorio de datos de negocio de la app: traduce HTTP ↔ modelos tipados.
/// Solo habla con `/api` a través de [ClienteApi] (RNF-01); nunca decide permisos.
class RepositorioApi {
  const RepositorioApi(this._api);
  final ClienteApi _api;

  List<T> _lista<T>(dynamic cuerpo, T Function(Map<String, dynamic>) desdeJson) {
    final filas = cuerpo as List<dynamic>;
    return filas.map((f) => desdeJson(Map<String, dynamic>.from(f as Map))).toList();
  }

  Future<List<MaquinaPanel>> panel() async =>
      _lista((await _api.get('/api/v1/maquinas/panel/'))['maquinas'], MaquinaPanel.fromJson);

  Future<List<AlertaItem>> alertas() async => _lista(await _api.get('/api/v1/alertas/'), AlertaItem.fromJson);

  Future<List<ParoItem>> paros({int? maquinaId}) async {
    final ruta = maquinaId == null ? '/api/v1/paros/' : '/api/v1/paros/?maquina_id=$maquinaId';
    return _lista((await _api.get(ruta))['paros'], ParoItem.fromJson);
  }

  Future<void> crearParo({
    required int maquina, required DateTime inicio, DateTime? fin, required String tipo, required String causa,
  }) async {
    await _api.post('/api/v1/paros/', {
      'maquina': maquina, 'inicio': inicio.toUtc().toIso8601String(),
      'fin': fin?.toUtc().toIso8601String(), 'tipo': tipo, 'causa': causa,
    });
  }

  /// RF-05: cierra un paro abierto con la hora de fin; el servidor valida, escribe bitácora y devuelve 409 si ya estaba cerrado.
  Future<ParoItem> cerrarParo(int id, DateTime fin) async => ParoItem.fromJson(
        Map<String, dynamic>.from(await _api.patch('/api/v1/paros/$id/cerrar/', {
          'fin': fin.toUtc().toIso8601String(),
        }) as Map),
      );

  Future<List<BorradorItem>> borradores() async => _lista(await _api.get('/api/v1/borradores/'), BorradorItem.fromJson);

  Future<void> decidirBorrador(int id, {required bool aprobar}) =>
      _api.post('/api/v1/borradores/$id/${aprobar ? 'aprobar' : 'rechazar'}/', {});

  Future<List<ComponenteItem>> componentes() async => _lista(await _api.get('/api/v1/componentes/'), ComponenteItem.fromJson);

  Future<void> crearComponente({
    required String nombre, required String tipo, String fuente = '', String url = '', String? fecha,
  }) async {
    await _api.post('/api/v1/componentes/', {
      'nombre': nombre, 'tipo': tipo, 'fuente': fuente, 'url_oficial': url,
      'fecha_verificacion': ?fecha,
    });
  }

  Future<void> desactivarComponente(int id) => _api.post('/api/v1/componentes/$id/desactivar/', {});

  Future<List<EntradaBitacoraItem>> bitacora() async =>
      _lista(await _api.get('/api/v1/bitacora/'), EntradaBitacoraItem.fromJson);

  Future<void> escribirBitacora({required int maquina, required String accion}) =>
      _api.post('/api/v1/bitacora/', {'maquina': maquina, 'accion': accion});

  Future<String> informe(int maquinaId) => _api.getTexto('/api/v1/informes/tecnico/?maquina_id=$maquinaId');

  Future<List<Notificacion>> notificaciones() async =>
      _lista(await _api.get('/api/v1/notificaciones/'), Notificacion.fromJson);

  Future<int> notificacionesSinLeer() async {
    final cuerpo = await _api.get('/api/v1/notificaciones/sin-leer/');
    return int.tryParse((cuerpo is Map ? cuerpo['cantidad'] : null)?.toString() ?? '') ?? 0;
  }

  Future<Notificacion> marcarNotificacionLeida(int id) async => Notificacion.fromJson(
        Map<String, dynamic>.from(await _api.post('/api/v1/notificaciones/$id/leer/', {}) as Map),
      );

  Future<MaquinaCreada> crearMaquina({
    required String nombre, required String numeroSerie, required String marca,
    required String modelo, required String fechaCompra, required double umbral,
  }) async =>
      MaquinaCreada.fromJson(Map<String, dynamic>.from(await _api.post('/api/v1/maquinas/', {
        'nombre': nombre, 'numero_serie': numeroSerie, 'marca': marca, 'modelo': modelo,
        'fecha_compra': fechaCompra, 'umbral': umbral,
      }) as Map));
}

final repositorioApiProvider = Provider<RepositorioApi>((ref) => RepositorioApi(ref.watch(clienteApiProvider)));
