import 'dart:async';
import 'dart:convert';
import 'dart:io' show HttpClient, SocketException, TlsException;

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as h;
import 'package:http/io_client.dart';
import 'package:uuid/uuid.dart';

import '../registro/registro.dart';
import '../sesion/almacen_de_tokens.dart';
import '../sesion/sesion.dart';
import 'ca_de_desarrollo.dart';
import 'rutas_de_auth.dart';

/// URL del proxy C-02. Flutter NUNCA llama a un microservicio directo (RNF-01); solo existe esta base.
/// Sin valor por defecto: el build debe pasar `--dart-define=API_URL=https://<proxy>:8443` (F-02).
const urlDelProxy = String.fromEnvironment('API_URL');

/// Valida la base antes de crear el cliente. Falla cerrado: una URL vacía, HTTP o relativa no llega a la red.
/// El mensaje es accionable para quien compila y para quien despliega; nunca se muestra al usuario final.
String validarUrlDelProxy(String valor) {
  final uri = Uri.tryParse(valor);
  if (uri == null || uri.scheme != 'https' || uri.host.isEmpty) {
    throw StateError(
      'API_URL debe ser una URL HTTPS absoluta al proxy C-02 '
      '(por ejemplo, --dart-define=API_URL=https://10.0.2.2:8443); recibido: "$valor".',
    );
  }
  if (uri.hasQuery || uri.hasFragment) {
    throw StateError('API_URL no admite consulta ni fragmento: "$valor".');
  }
  return valor.replaceFirst(RegExp(r'/+$'), '');
}

/// Base de los fallos de transporte. Quien solo necesita fallar cerrado captura esta
/// interfaz sin enumerar causas; quien informa al usuario elige el mensaje según la causa.
abstract class FalloDeRed implements Exception {}

/// No hay ruta hasta el servidor (DNS, red, conexión rechazada). Cuando se relanza
/// desde una caché de lectura lleva el último dato bueno y su hora.
class SinConexion implements FalloDeRed {
  const SinConexion([this.guardados, this.actualizadoEn]);
  final Object? guardados;
  final DateTime? actualizadoEn;
}

/// El servidor no respondió a tiempo. Con Render Free suele significar arranque en frío,
/// no falta de internet: por eso se reintenta una vez antes de declararlo.
class TiempoAgotado implements FalloDeRed {}

/// TLS falló: certificado no confiable o fecha del teléfono desfasada. No es falta de red.
class ErrorDeCertificado implements FalloDeRed {}

class SesionVencida implements Exception {}

class ErrorDelServidor implements Exception {
  ErrorDelServidor(this.estado, this.detalle, {this.reintentarEn, this.erroresPorCampo = const {}});
  final int estado;
  final String detalle; // texto en lenguaje humano que manda el servidor; nunca se muestran códigos (DESIGN §7)
  /// Solo en 429: la espera que indica `Retry-After` en segundos (DU-2). Una fecha HTTP u otro valor no se interpretan.
  final Duration? reintentarEn;
  /// Errores de validación de DRF por campo (`{"causa": ["..."]}`), para pintarlos junto al campo.
  final Map<String, List<String>> erroresPorCampo;

  String? mensajeDeCampo(String campo) => erroresPorCampo[campo]?.firstOrNull;
}

Duration? _esperaDe(Map<String, String> cabeceras) {
  final s = int.tryParse((cabeceras['retry-after'] ?? '').trim());
  return s == null || s < 0 ? null : Duration(seconds: s);
}

/// Estado de conexión: lo actualiza el cliente al ver fallos de red o respuestas correctas.
class ConexionNotifier extends Notifier<bool> {
  @override
  bool build() => true;
  void fijar(bool enLinea) => state = enLinea;
}

final conexionProvider = NotifierProvider<ConexionNotifier, bool>(ConexionNotifier.new);

class ClienteApi {
  ClienteApi({required this.base, required this.tokens, required this.alVencerSesion, required this.alCambiarConexion, this.timeout = const Duration(seconds: 10), this.timeoutLargo = const Duration(seconds: 90), h.Client? cliente, this.registro, this.despertarAntes = false, this.ahora = DateTime.now}) : _http = cliente ?? h.Client();
  final String base;
  final AlmacenDeTokens tokens;
  final void Function() alVencerSesion;
  final void Function(bool enLinea) alCambiarConexion;
  /// Margen normal. Render Free duerme tras 15 min y el primer arranque tarda ~90 s (ADR 0040).
  final Duration timeout;
  /// Margen del segundo intento, cuando el servidor puede estar despertando.
  final Duration timeoutLargo;
  final h.Client _http;
  /// Con un servidor que se duerme (Render Free), un envío espera primero a que responda `salud`.
  final bool despertarAntes;
  /// Reloj inyectable para las pruebas.
  final DateTime Function() ahora;
  /// Render duerme tras 15 min sin peticiones: con una respuesta más reciente que esto no hace falta preguntar.
  static const _sigueDespierto = Duration(minutes: 14);
  DateTime? _ultimaRespuesta;
  Future<void>? _despertarEnVuelo;

  Future<void> _despertar() async {
    final ultima = _ultimaRespuesta;
    if (!despertarAntes || (ultima != null && ahora().difference(ultima) < _sigueDespierto)) return;
    await (_despertarEnVuelo ??= _preguntarSalud().whenComplete(() => _despertarEnVuelo = null));
  }

  /// Los fallos de red salen como en cualquier petición, y entonces no se envía nada.
  Future<void> _preguntarSalud() async {
    try {
      await _enviar('GET', '/api/v1/salud', reintentoFrio: true);
    } on ErrorDelServidor {
      // Respondió, aunque sea con error: ya está despierto y el envío informará el suyo.
    }
  }
  /// Registro estructurado de la app (una línea por petición); nulo en las pruebas que no lo miran.
  final Registro? registro;

  String _idDePeticion() => const Uuid().v4().replaceAll('-', '');

  void _registrarPeticion(String ruta, String id, Stopwatch reloj, {int? estado, String? motivo}) {
    registro?.evento('http', capa: 'red', ruta: ruta, estado: estado, ms: reloj.elapsedMilliseconds,
        id: id, motivo: motivo, nivel: motivo == null ? 'INFO' : 'WARNING');
  }

  /// Refresh en vuelo (S8a). El servidor rota el refresh en cada uso, así que dos peticiones que reciben 401 a la vez no pueden
  /// refrescar cada una por su cuenta: la segunda espera al refresh en curso. Un solo refresh a la vez, por cliente.
  Future<String?>? _refrescoEnVuelo;

  /// Solo rutas bajo /api/: cualquier otra es un error de programación, no una petición.
  Uri _uri(String ruta) {
    if (!ruta.startsWith('/api/')) throw ArgumentError('Flutter solo llama a /api (RNF-01): $ruta');
    return Uri.parse('$base$ruta');
  }

  Future<dynamic> get(String ruta) => _enviar('GET', ruta);
  Future<dynamic> post(String ruta, Object cuerpo) => _enviar('POST', ruta, cuerpo: cuerpo);
  /// RF-05: cerrar y corregir un paro usa PATCH sobre el recurso de la PYME del token.
  Future<dynamic> patch(String ruta, Object cuerpo) => _enviar('PATCH', ruta, cuerpo: cuerpo);

  /// Descarga un recurso no JSON (el informe técnico Markdown de C-03). Mismo token, mismo proxy.
  Future<String> getTexto(String ruta) async => (await _enviar('GET', ruta, texto: true)) as String;

  /// Pide un acceso nuevo con el refresh guardado. Devuelve el acceso nuevo o `null` si el servidor ya no acepta el refresh
  /// (en ese caso borra los tokens: no se deja una credencial muerta). Ante un [FalloDeRed] conserva los tokens
  /// para reintentar; sin red [SinConexion], timeout [TiempoAgotado] y TLS [ErrorDeCertificado].
  Future<String?> _refrescar() => _refrescoEnVuelo ??= _hacerRefresco().whenComplete(() => _refrescoEnVuelo = null);

  /// Renueva el acceso con el refresh guardado al arrancar la app. Devuelve el acceso
  /// nuevo o `null` si el servidor ya no acepta el refresh (en ese caso borra los tokens).
  Future<String?> renovarAcceso() => _refrescar();

  Future<String?> _hacerRefresco() async {
    final refresco = await tokens.leerRefresco();
    if (refresco == null) return null;
    await _despertar();
    final id = _idDePeticion();
    final reloj = Stopwatch()..start();
    final peticion = h.Request('POST', _uri(RutasDeAuth.refresco))
      ..headers['Content-Type'] = 'application/json'
      ..headers['Accept'] = 'application/json'
      ..headers['X-Request-ID'] = id
      ..body = jsonEncode({'refresh': refresco});
    h.Response r;
    try {
      r = await h.Response.fromStream(await _http.send(peticion).timeout(timeout));
    } on SocketException {
      _registrarPeticion(RutasDeAuth.refresco, id, reloj, motivo: 'sin_conexion');
      alCambiarConexion(false);
      throw SinConexion();
    } on TimeoutException {
      _registrarPeticion(RutasDeAuth.refresco, id, reloj, motivo: 'tiempo_agotado');
      throw TiempoAgotado();
    } on TlsException {
      _registrarPeticion(RutasDeAuth.refresco, id, reloj, motivo: 'certificado');
      throw ErrorDeCertificado();
    } on h.ClientException {
      _registrarPeticion(RutasDeAuth.refresco, id, reloj, motivo: 'sin_conexion');
      alCambiarConexion(false);
      throw SinConexion();
    }
    _registrarPeticion(RutasDeAuth.refresco, id, reloj, estado: r.statusCode);
    if (r.statusCode == 401 || r.statusCode == 403) {
      await tokens.borrar();
      return null;
    }
    if (r.statusCode >= 400) {
      // Un 5xx o un 429 no prueba que el refresh sea inválido: se conserva la sesión y se reintenta.
      throw ErrorDelServidor(r.statusCode, 'No se pudo renovar la sesión.',
          reintentarEn: r.statusCode == 429 ? _esperaDe(r.headers) : null);
    }
    final cuerpo = r.body.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    final acceso = cuerpo is Map ? cuerpo['access'] : null;
    if (acceso is! String) return null;
    // Con rotación el servidor manda un refresh nuevo; si no viene, se conserva el que ya había.
    final nuevo = cuerpo['refresh'];
    await tokens.guardar(acceso: acceso, refresco: nuevo is String ? nuevo : refresco);
    return acceso;
  }

  Future<dynamic> _enviar(String metodo, String ruta, {Object? cuerpo, bool reintentado = false, bool texto = false, bool reintentoFrio = false}) async {
    if (metodo != 'GET' && metodo != 'HEAD') await _despertar();
    final acceso = await tokens.leerAcceso();
    final id = _idDePeticion();
    final reloj = Stopwatch()..start();
    final peticion = h.Request(metodo, _uri(ruta))
      ..headers['Content-Type'] = 'application/json'
      ..headers['Accept'] = 'application/json'
      // El proxy lo respeta si tiene 32 hex: así su línea y la de la app comparten request_id.
      ..headers['X-Request-ID'] = id;
    if (acceso != null) peticion.headers['Authorization'] = 'Bearer $acceso';
    if (cuerpo != null) peticion.body = jsonEncode(cuerpo);
    h.Response r;
    try {
      r = await h.Response.fromStream(await _http.send(peticion).timeout(reintentoFrio ? timeoutLargo : timeout));
    } on SocketException {
      _registrarPeticion(ruta, id, reloj, motivo: 'sin_conexion');
      alCambiarConexion(false);
      throw SinConexion();
    } on TimeoutException {
      // El plan Free duerme tras 15 min: el primer arranque puede tardar ~90 s (ADR 0040).
      // Solo se reintenta lo idempotente: repetir un POST/PATCH a ciegas duplica altas y decisiones.
      final idempotente = metodo == 'GET' || metodo == 'HEAD';
      _registrarPeticion(ruta, id, reloj, motivo: 'tiempo_agotado');
      if (!reintentoFrio && idempotente) return _enviar(metodo, ruta, cuerpo: cuerpo, reintentado: reintentado, texto: texto, reintentoFrio: true);
      throw TiempoAgotado();
    } on TlsException {
      // Certificado no confiable o reloj desfasado: hay red, pero no se puede verificar el servidor.
      _registrarPeticion(ruta, id, reloj, motivo: 'certificado');
      throw ErrorDeCertificado();
    } on h.ClientException {
      _registrarPeticion(ruta, id, reloj, motivo: 'sin_conexion');
      alCambiarConexion(false);
      throw SinConexion();
    }
    alCambiarConexion(true);
    _ultimaRespuesta = ahora();
    _registrarPeticion(ruta, id, reloj, estado: r.statusCode);
    if (r.statusCode == 401 && !RutasDeAuth.deSesion.contains(ruta)) {
      // RF-01: se intenta refrescar una vez sin perder lo que la persona hacía; si el refresh no vale, se pide reautenticar.
      if (!reintentado && await _refrescar() != null) return _enviar(metodo, ruta, cuerpo: cuerpo, reintentado: true, texto: texto, reintentoFrio: reintentoFrio);
      alVencerSesion();
      throw SesionVencida();
    }
    final cuerpoTexto = utf8.decode(r.bodyBytes);
    dynamic cuerpoJson;
    if (!texto && r.body.isNotEmpty) {
      try {
        cuerpoJson = jsonDecode(cuerpoTexto);
      } on FormatException {
        // Un 502 del proxy llega en HTML: si es un error, se informa como tal; un 200 ilegible sigue siendo un fallo.
        if (r.statusCode < 400) rethrow;
      }
    }
    if (r.statusCode >= 400) {
      // ADR 0016: el servidor manda RFC 9457 (`detail` + extensiones). Se acepta `detalle` solo
      // para no dejar el mensaje en blanco si la app habla con un despliegue anterior.
      final d = cuerpoJson is Map ? (cuerpoJson['detail'] ?? cuerpoJson['detalle'] ?? '').toString() : '';
      final porCampo = <String, List<String>>{};
      if (cuerpoJson is Map) {
        for (final entrada in cuerpoJson.entries) {
          if (entrada.key == 'detail' || entrada.key == 'detalle' || entrada.key == 'type' ||
              entrada.key == 'title' || entrada.key == 'status') {
            continue;
          }
          final valor = entrada.value;
          if (entrada.key == 'campos') {
            // Forma canónica del núcleo: `{campo: [mensajes]}`; se acepta la lista durante la transición.
            if (valor is Map) {
              for (final campo in valor.entries) {
                final mensajes = campo.value;
                porCampo[campo.key.toString()] =
                    mensajes is List ? mensajes.map((m) => m.toString()).toList() : [mensajes.toString()];
              }
              continue;
            }
            if (valor is List) {
              // Núcleo anterior: solo los nombres de campo, sin el mensaje del validador (API3:2023).
              for (final nombre in valor) {
                porCampo[nombre.toString()] = const [];
              }
              continue;
            }
          }
          porCampo[entrada.key.toString()] =
              valor is List ? valor.map((v) => v.toString()).toList() : [valor.toString()];
        }
      }
      throw ErrorDelServidor(r.statusCode, d, reintentarEn: r.statusCode == 429 ? _esperaDe(r.headers) : null, erroresPorCampo: porCampo);
    }
    return texto ? cuerpoTexto : cuerpoJson;
  }
}

final almacenDeTokensProvider = Provider<AlmacenDeTokens>((ref) => AlmacenDeTokens.porPlataforma());

final registroProvider = Provider<Registro>((ref) => Registro());

/// Solo en desarrollo: si se compiló con la CA local, el cliente la confía además de las roots.
h.Client? clienteHttpDeDesarrollo() {
  final contexto = contextoConCaLocal();
  return contexto == null ? null : IOClient(HttpClient(context: contexto));
}

final clienteApiProvider = Provider<ClienteApi>((ref) => ClienteApi(
      despertarAntes: true,
      base: validarUrlDelProxy(urlDelProxy),
      tokens: ref.watch(almacenDeTokensProvider),
      alVencerSesion: () => ref.read(sesionProvider.notifier).marcarVencida(),
      alCambiarConexion: (v) => ref.read(conexionProvider.notifier).fijar(v),
      registro: ref.watch(registroProvider),
      cliente: clienteHttpDeDesarrollo(),
    ));
