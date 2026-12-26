import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../red/cliente_api.dart';
import 'modelos.dart';

/// Único repositorio de datos de negocio de la app: traduce HTTP ↔ modelos tipados.
/// Solo habla con `/api` a través de [ClienteApi] (RNF-01); nunca decide permisos.
class RepositorioApi {
  const RepositorioApi(this._api);
  final ClienteApi _api;

  /// DT-64: las listas de C-03 llegan paginadas (`{count, results}`). Se acepta también una lista
  /// plana para no romper despliegues con un núcleo anterior durante la transición.
  List<T> _lista<T>(dynamic cuerpo, T Function(Map<String, dynamic>) desdeJson) {
    final filas = cuerpo is Map ? (cuerpo['results'] as List?) : cuerpo as List<dynamic>?;
    if (filas == null) return <T>[];
    return filas.map((f) => desdeJson(Map<String, dynamic>.from(f as Map))).toList();
  }

  Future<List<MaquinaPanel>> panel() async =>
      _lista((await _api.get('/api/v1/maquinas/panel/'))['maquinas'], MaquinaPanel.fromJson);

  /// Cola «Hoy»: el servidor centraliza la prioridad y la carga parcial por grupo.
  Future<ColaDeHoy> hoy() async =>
      ColaDeHoy.fromJson(Map<String, dynamic>.from(await _api.get('/api/v1/hoy/') as Map));

  /// Alertas de una Máquina, la más reciente primero. El servidor filtra y ordena.
  /// Se descartan las ajenas por si el servidor aún no conoce el filtro y devuelve todas.
  Future<List<AlertaItem>> alertas({required int maquinaId}) async =>
      _lista(await _api.get('/api/v1/alertas/?maquina_id=$maquinaId'), AlertaItem.fromJson)
          .where((a) => a.maquinaId == maquinaId)
          .toList();

  /// Una Alerta por su ID: la pantalla de detalle no depende de la lista completa.
  Future<AlertaItem> alerta(int id) async =>
      AlertaItem.fromJson(Map<String, dynamic>.from(await _api.get('/api/v1/alertas/$id/') as Map));

  /// RF-10: indicadores del mes. El filtro de máquina lo decide el servidor (BOLA → 404).
  Future<TableroIndicadores> tablero() async => TableroIndicadores.fromJson(
        Map<String, dynamic>.from(await _api.get('/api/v1/tablero/') as Map));

  /// S7: feedback humano sobre el Diagnóstico o el Repuesto propuesto.
  Future<void> enviarFeedback({required String tipo, required int referenciaId, required String valor,
      String nota = ''}) => _api.post('/api/v1/feedback/', {
        'tipo': tipo, 'referencia_id': referenciaId, 'valor': valor, 'nota': nota,
      });

  Future<Map<String, dynamic>> metricasDeCalidad() async =>
      Map<String, dynamic>.from(await _api.get('/api/v1/metricas/calidad/') as Map);

  /// S6: Conversación con el Asistente (solo lectura, citas verificadas).
  Future<ConversacionCreada> crearConversacion({required String contextoTipo, required int contextoId,
      required String pregunta}) async => ConversacionCreada.fromJson(
        Map<String, dynamic>.from(await _api.post('/api/v1/conversaciones/', {
          'contexto_tipo': contextoTipo, 'contexto_id': contextoId, 'pregunta': pregunta,
        }) as Map));

  Future<ConversacionCreada> enviarMensaje(int conversacionId, {required String contextoTipo,
      required int contextoId, required String pregunta}) async => ConversacionCreada.fromJson(
        Map<String, dynamic>.from(await _api.post('/api/v1/conversaciones/$conversacionId/mensajes/', {
          'contexto_tipo': contextoTipo, 'contexto_id': contextoId, 'pregunta': pregunta,
        }) as Map));

  Future<List<MensajeDeConversacionItem>> conversacion(int conversacionId) async =>
      _lista(await _api.get('/api/v1/conversaciones/$conversacionId/'), MensajeDeConversacionItem.fromJson);

  /// S4: Plan de mantenimiento por Máquina (con fechas y fuentes aprobadas).
  Future<PlanDeMantenimientoItem> planDeMantenimiento(int maquinaId) async => PlanDeMantenimientoItem.fromJson(
        Map<String, dynamic>.from(await _api.get('/api/v1/maquinas/$maquinaId/plan-de-mantenimiento/') as Map));

  Future<List<ParoItem>> paros({int? maquinaId}) async =>
      (await parosPaginados(maquinaId: maquinaId)).items;

  /// RF-21: una página del historial, siempre de la PYME del token. El servidor corta en
  /// 100 filas (DT-64) y devuelve `total`; la pantalla lo dice y pide la siguiente por `offset`.
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async {
    final consulta = [
      'limite=$limite',
      'offset=$offset',
      if (maquinaId != null) 'maquina_id=$maquinaId',
    ].join('&');
    final cuerpo = await _api.get('/api/v1/paros/?$consulta');
    final mapa = cuerpo is Map ? cuerpo : const <String, dynamic>{};
    final filas = (mapa['paros'] as List?) ?? (cuerpo is List ? cuerpo : const []);
    return PaginaDeParos(
      items: filas.map((f) => ParoItem.fromJson(Map<String, dynamic>.from(f as Map))).toList(),
      total: (mapa['total'] as num?)?.toInt() ?? filas.length,
      offset: (mapa['offset'] as num?)?.toInt() ?? offset,
      limite: (mapa['limite'] as num?)?.toInt() ?? limite,
    );
  }

  Future<ParoItem> paro(int id) async =>
      ParoItem.fromJson(Map<String, dynamic>.from(await _api.get('/api/v1/paros/$id/') as Map));

  Future<void> crearParo({
    required int maquina, required DateTime inicio, DateTime? fin, required String tipo, required String causa,
    String? uuidCliente,
  }) async {
    await _api.post('/api/v1/paros/', {
      'maquina': maquina, 'inicio': inicio.toUtc().toIso8601String(),
      'fin': fin?.toUtc().toIso8601String(), 'tipo': tipo, 'causa': causa,
      'uuid_cliente': ?uuidCliente,
    });
  }

  /// RF-05: cierra un paro abierto con la hora de fin; el servidor valida, escribe bitácora y devuelve 409 si ya estaba cerrado.
  Future<ParoItem> cerrarParo(int id, DateTime fin) async => ParoItem.fromJson(
        Map<String, dynamic>.from(await _api.patch('/api/v1/paros/$id/cerrar/', {
          'fin': fin.toUtc().toIso8601String(),
        }) as Map),
      );

  /// Matriz §3.3: el Técnico confirma un paro marcado por reloj desfasado.
  Future<ParoItem> revisarParo(int id) async => ParoItem.fromJson(
        Map<String, dynamic>.from(await _api.patch('/api/v1/paros/$id/revisar/', {}) as Map),
      );

  Future<List<BorradorItem>> borradores() async => _lista(await _api.get('/api/v1/borradores/'), BorradorItem.fromJson);

  /// S8/S9: Checkout Session hospedada, sin campos de tarjeta.
  Future<PagoDePruebaItem> crearPagoDePrueba(int borradorId) async => PagoDePruebaItem.fromJson(
        Map<String, dynamic>.from(await _api.post('/api/v1/borradores/$borradorId/pago/', {}) as Map));

  Future<PagoDePruebaItem> estadoPago(int pagoId) async => PagoDePruebaItem.fromJson(
        Map<String, dynamic>.from(await _api.get('/api/v1/pagos/$pagoId/') as Map));

  Future<void> decidirBorrador(int id, {required bool aprobar}) =>
      _api.post('/api/v1/borradores/$id/${aprobar ? 'aprobar' : 'rechazar'}/', {});

  Future<List<ComponenteItem>> componentes() async => _lista(await _api.get('/api/v1/componentes/'), ComponenteItem.fromJson);

  /// S1: ingesta web bajo demanda, con vista previa antes de aprobar.
  Future<List<IngestaItem>> ingestas() async => _lista(await _api.get('/api/v1/ingestas/'), IngestaItem.fromJson);

  Future<IngestaItem> crearIngesta({required String url, required String marca, required String modelo}) async =>
      IngestaItem.fromJson(Map<String, dynamic>.from(await _api.post('/api/v1/ingestas/', {
            'url': url, 'marca': marca, 'modelo': modelo,
          }) as Map));

  Future<IngestaItem> vistaPreviaIngesta(int id) async => IngestaItem.fromJson(
        Map<String, dynamic>.from(await _api.get('/api/v1/ingestas/$id/vista-previa/') as Map));

  Future<List<TareaExtraidaItem>> tareasDeIngesta(int id) async =>
      _lista(await _api.get('/api/v1/ingestas/$id/tareas/'), TareaExtraidaItem.fromJson);

  Future<void> guardarTareasIngesta(int id, List<TareaExtraidaItem> tareas) =>
      _api.patch('/api/v1/ingestas/$id/tareas/', {'tareas': tareas.map((t) => t.aJson()).toList()});

  Future<ConsultaBorrador> consultarBorrador(int id, String pregunta) async => ConsultaBorrador.fromJson(
        Map<String, dynamic>.from(await _api.post('/api/v1/ingestas/$id/consultar/', {'pregunta': pregunta}) as Map));

  /// F3: bandeja de Manuales pendientes de aprobación de R-04.
  Future<List<ManualItem>> manuales() async => _lista(await _api.get('/api/v1/manuales/'), ManualItem.fromJson);

  Future<ManualItem> manual(int id) async => ManualItem.fromJson(
        Map<String, dynamic>.from(await _api.get('/api/v1/manuales/$id/') as Map));

  Future<void> decidirManual(int id, {required bool aprobar}) =>
      _api.post('/api/v1/manuales/$id/${aprobar ? 'aprobar' : 'rechazar'}/', {});

  Future<void> crearComponente({
    required String nombre, required String tipo, String fuente = '', String url = '', String? fecha,
  }) async {
    await _api.post('/api/v1/componentes/', {
      'nombre': nombre, 'tipo': tipo, 'fuente': fuente, 'url_oficial': url,
      'fecha_verificacion': ?fecha,
    });
  }

  Future<void> desactivarComponente(int id) => _api.post('/api/v1/componentes/$id/desactivar/', {});

  /// RF-26 a RF-29: CRUD del catálogo desde la pestaña de administración. El servidor decide el rol.
  Future<void> editarComponente(int id, {required String nombre, required String tipo, required String fuente}) =>
      _api.patch('/api/v1/componentes/$id/', {'nombre': nombre, 'tipo': tipo, 'fuente': fuente});

  Future<List<ComponenteItem>> repuestos() async => _lista(await _api.get('/api/v1/repuestos/'), ComponenteItem.fromJson);

  Future<ComponenteItem> crearRepuesto({required String nombre, required String tipo, required String fuente}) async =>
      ComponenteItem.fromJson(Map<String, dynamic>.from(await _api.post('/api/v1/repuestos/', {
            'nombre': nombre, 'tipo': tipo, 'fuente': fuente,
          }) as Map));

  Future<void> editarRepuesto(int id, {required String nombre, required String tipo, required String fuente}) =>
      _api.patch('/api/v1/repuestos/$id/', {'nombre': nombre, 'tipo': tipo, 'fuente': fuente});

  Future<void> desactivarRepuesto(int id) => _api.post('/api/v1/repuestos/$id/desactivar/', {});

  Future<List<EntradaBitacoraItem>> bitacora({int? maquinaId, String? tipo}) async {
    final consulta = [
      if (maquinaId != null) 'maquina=$maquinaId',
      if (tipo != null && tipo.isNotEmpty) 'tipo=$tipo',
    ].join('&');
    final ruta = consulta.isEmpty ? '/api/v1/bitacora/' : '/api/v1/bitacora/?$consulta';
    return _lista(await _api.get(ruta), EntradaBitacoraItem.fromJson);
  }

  Future<void> escribirBitacora({required int maquina, required String accion}) =>
      _api.post('/api/v1/bitacora/', {'maquina': maquina, 'accion': accion});

  Future<String> informe(int maquinaId) => _api.getTexto('/api/v1/informes/tecnico/?maquina_id=$maquinaId');

  /// RF-35: la empresa y el rol los pone el servidor desde la sesión.
  Future<void> enviarRecomendacion(String texto) => _api.post('/api/v1/recomendaciones/', {'texto': texto});

  Future<PaginaDeRecomendaciones> recomendaciones({int pagina = 1}) async {
    final cuerpo = await _api.get('/api/observacion/v1/recomendaciones/?page=$pagina') as Map;
    return PaginaDeRecomendaciones(
      total: (cuerpo['count'] as num?)?.toInt() ?? 0,
      items: _lista(cuerpo['results'], RecomendacionItem.fromJson),
    );
  }

  Future<List<Notificacion>> notificaciones() async =>
      _lista(await _api.get('/api/v1/notificaciones/'), Notificacion.fromJson);

  Future<int> notificacionesSinLeer() async {
    final cuerpo = await _api.get('/api/v1/notificaciones/sin-leer/');
    return int.tryParse((cuerpo is Map ? cuerpo['cantidad'] : null)?.toString() ?? '') ?? 0;
  }

  Future<Notificacion> marcarNotificacionLeida(int id) async => Notificacion.fromJson(
        Map<String, dynamic>.from(await _api.post('/api/v1/notificaciones/$id/leer/', {}) as Map),
      );

  Future<int> marcarTodasNotificacionesLeidas() async {
    final cuerpo = await _api.post('/api/v1/notificaciones/leer-todas/', {});
    return int.tryParse((cuerpo is Map ? cuerpo['cantidad'] : null)?.toString() ?? '') ?? 0;
  }

  Future<Map<String, dynamic>> trazasDelAsistente() async {
    final datos = await _api.get('/api/observacion/v1/trazas/') as Map<String, dynamic>;
    return {
      'trazas': (datos['trazas'] as List<dynamic>).map((x) => TrazaAsistente.fromJson(Map<String, dynamic>.from(x as Map))).toList(),
      'resumen': Map<String, dynamic>.from(datos['resumen'] as Map),
    };
  }

  Future<List<LogDeSistema>> logsDelSistema({String? nivel, String? componente, String? solicitud,
      String? texto, int limite = 50, int offset = 0}) async {
    final consulta = [
      if (nivel != null && nivel.isNotEmpty) 'nivel=$nivel',
      if (componente != null && componente.isNotEmpty) 'componente=${Uri.encodeQueryComponent(componente)}',
      if (solicitud != null && solicitud.isNotEmpty) 'solicitud=${Uri.encodeQueryComponent(solicitud)}',
      if (texto != null && texto.isNotEmpty) 'q=${Uri.encodeQueryComponent(texto)}',
      'limite=$limite', 'offset=$offset',
    ].join('&');
    final cuerpo = await _api.get('/api/observacion/v1/logs/?$consulta');
    final logs = (cuerpo is Map ? cuerpo['logs'] : null) as List<dynamic>? ?? const [];
    return logs.map((x) => LogDeSistema.fromJson(Map<String, dynamic>.from(x as Map))).toList();
  }

  Future<List<EventoDeComponente>> eventosDeLaPlataforma({String? componente}) async {
    final sufijo = componente == null ? '' : '?componente=${Uri.encodeComponent(componente)}';
    return _lista((await _api.get('/api/observacion/v1/eventos/$sufijo'))['eventos'], EventoDeComponente.fromJson);
  }

  /// Comprueba un componente sin modificar datos: solo lectura.
  Future<EventoDeComponente> comprobarComponente(String componente) async => EventoDeComponente.fromJson(
        Map<String, dynamic>.from(await _api.post('/api/observacion/v1/comprobar/', {'componente': componente}) as Map));

  /// R-05: panel operativo. Solo salud y bitácoras de plataforma, nunca datos de negocio.
  Future<List<ComponenteSalud>> componentesDeLaPlataforma() async => _lista(
        (await _api.get('/api/observacion/v1/componentes/'))['componentes'], ComponenteSalud.fromJson);

  Future<List<EntradaPlataforma>> bitacoraDeLaPlataforma() async => _lista(
        (await _api.get('/api/observacion/v1/bitacora/'))['entradas'], EntradaPlataforma.fromJson);

  /// Para elegir la empresa al dar de alta un usuario o una máquina.
  /// Todas las cuentas, página a página: en la plataforma son pocas.
  Future<List<CuentaDePlataforma>> cuentasDeLaPlataforma() async {
    final cuentas = <CuentaDePlataforma>[];
    for (var pagina = 1;; pagina++) {
      final cuerpo = await _api.get('/api/observacion/v1/usuarios/listado/?page=$pagina');
      cuentas.addAll(_lista(cuerpo['results'], CuentaDePlataforma.fromJson));
      if (cuerpo['next'] == null) return cuentas;
    }
  }

  Future<void> cambiarEstadoDeCuenta(int id, {required bool activa}) async {
    await _api.post('/api/observacion/v1/usuarios/$id/estado/', {'activo': activa});
  }

  Future<void> restablecerClave(int id, String password) async {
    await _api.post('/api/observacion/v1/usuarios/$id/clave/', {'password': password});
  }

  Future<List<PymeItem>> pymes() async => _lista(
        (await _api.get('/api/observacion/v1/pymes/?page_size=100'))['results'], PymeItem.fromJson);

  Future<int> crearPyme({required String nombre, required String limiteMonto}) async => int.tryParse(
        (await _api.post('/api/observacion/v1/pymes/', {'nombre': nombre, 'limite_monto': limiteMonto}))['id'].toString()) ?? 0;

  Future<int> crearUsuarioPlataforma({required String email, required String password, required String nombre, required String rol, int? pyme}) async =>
      int.tryParse((await _api.post('/api/observacion/v1/usuarios/', {
            'email': email, 'password': password, 'nombre': nombre, 'rol': rol,
            'pyme': ?pyme,
          }))['id'].toString()) ?? 0;

  Future<int> crearMaquinaPlataforma({required int pyme, required String nombre, required String umbral}) async =>
      int.tryParse((await _api.post('/api/observacion/v1/maquinas/', {
            'pyme': pyme, 'nombre': nombre, 'umbral': umbral,
          }))['id'].toString()) ?? 0;

  Future<MaquinaCreada> crearMaquina({
    required String nombre, required String numeroSerie, required String marca,
    required String modelo, required String fechaCompra, double? umbral,
  }) async =>
      MaquinaCreada.fromJson(Map<String, dynamic>.from(await _api.post('/api/v1/maquinas/', {
        'nombre': nombre, 'numero_serie': numeroSerie, 'marca': marca, 'modelo': modelo,
        'fecha_compra': fechaCompra,
        // ADR 0062: en Modo Básico la app no pide umbral; omitirlo deja que el servidor lo fije.
        'umbral': ?umbral,
      }) as Map));
}

final repositorioApiProvider = Provider<RepositorioApi>((ref) => RepositorioApi(ref.watch(clienteApiProvider)));
