import 'dart:async';
import 'dart:convert';
import 'dart:io' show SocketException;

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as h;

import '../sesion/almacen_de_tokens.dart';
import '../sesion/sesion.dart';
import 'rutas_de_auth.dart';

/// URL del proxy C-02. Flutter NUNCA llama a un microservicio directo (RNF-01); solo existe esta base.
/// Sin valor por defecto: el build debe pasar `--dart-define=API_URL=https://<proxy>:8443`.
const urlDelProxy = String.fromEnvironment('API_URL');

/// Valida la base antes de crear el cliente. Falla cerrado: una URL vacía, HTTP o relativa no llega a la red.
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

class SinConexion implements Exception {}

class SesionVencida implements Exception {}

class ErrorDelServidor implements Exception {
  ErrorDelServidor(this.estado, this.detalle, {this.reintentarEn});
  final int estado;
  final String detalle; // texto en lenguaje humano que manda el servidor; nunca se muestran códigos (DESIGN §7)
  /// Solo en 429: la espera que indica `Retry-After` en segundos (DU-2). Una fecha HTTP u otro valor no se interpretan.
  final Duration? reintentarEn;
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
  ClienteApi({required this.base, required this.tokens, required this.alVencerSesion, required this.alCambiarConexion, h.Client? cliente}) : _http = cliente ?? h.Client();
  final String base;
  final AlmacenDeTokens tokens;
  final void Function() alVencerSesion;
  final void Function(bool enLinea) alCambiarConexion;
  final h.Client _http;

  /// Refresh en vuelo (S8a). El servidor rota el refresh en cada uso, así que dos peticiones que reciben 401 a la vez no pueden
  /// refrescar cada una por su cuenta: la segunda espera al refresh en curso. Un solo refresh a la vez, por cliente.
  Future<String?>? _refrescoEnVuelo;

  /// Solo rutas bajo /api/: cualquier otra es un error de programación, no una petición.
  Uri _uri(String ruta) {
    if (!ruta.startsWith('/api/')) throw ArgumentError('Flutter solo llama a /api (RNF-01): $ruta');
    return Uri.parse('$base$ruta');
  }

  Future<dynamic> get(String ruta) => _enviar('GET', ruta);
  Future<dynamic> post(String ruta, Object cuerpo) => _enviar('POST', ruta, cuerpo);

  /// Pide un acceso nuevo con el refresh guardado. Devuelve el acceso nuevo o `null` si el servidor ya no acepta el refresh
  /// (en ese caso borra los tokens: no se deja una credencial muerta). Sin red, lanza [SinConexion] y conserva los tokens.
  Future<String?> _refrescar() => _refrescoEnVuelo ??= _hacerRefresco().whenComplete(() => _refrescoEnVuelo = null);

  Future<String?> _hacerRefresco() async {
    final refresco = await tokens.leerRefresco();
    if (refresco == null) return null;
    final peticion = h.Request('POST', _uri(RutasDeAuth.refresco))
      ..headers['Content-Type'] = 'application/json'
      ..headers['Accept'] = 'application/json'
      ..body = jsonEncode({'refresh': refresco});
    h.Response r;
    try {
      r = await h.Response.fromStream(await _http.send(peticion).timeout(const Duration(seconds: 10)));
    } on SocketException {
      alCambiarConexion(false);
      throw SinConexion();
    } on TimeoutException {
      alCambiarConexion(false);
      throw SinConexion();
    } on h.ClientException {
      alCambiarConexion(false);
      throw SinConexion();
    }
    if (r.statusCode == 401 || r.statusCode == 403) {
      await tokens.borrar();
      return null;
    }
    if (r.statusCode >= 400) return null;
    final cuerpo = r.body.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    final acceso = cuerpo is Map ? cuerpo['access'] : null;
    if (acceso is! String) return null;
    // Con rotación el servidor manda un refresh nuevo; si no viene, se conserva el que ya había.
    final nuevo = cuerpo['refresh'];
    await tokens.guardar(acceso: acceso, refresco: nuevo is String ? nuevo : refresco);
    return acceso;
  }

  Future<dynamic> _enviar(String metodo, String ruta, [Object? cuerpo, bool reintentado = false]) async {
    final acceso = await tokens.leerAcceso();
    final peticion = h.Request(metodo, _uri(ruta))
      ..headers['Content-Type'] = 'application/json'
      ..headers['Accept'] = 'application/json';
    if (acceso != null) peticion.headers['Authorization'] = 'Bearer $acceso';
    if (cuerpo != null) peticion.body = jsonEncode(cuerpo);
    h.Response r;
    try {
      r = await h.Response.fromStream(await _http.send(peticion).timeout(const Duration(seconds: 10)));
    } on SocketException {
      alCambiarConexion(false);
      throw SinConexion();
    } on TimeoutException {
      alCambiarConexion(false);
      throw SinConexion();
    } on h.ClientException {
      alCambiarConexion(false);
      throw SinConexion();
    }
    alCambiarConexion(true);
    if (r.statusCode == 401 && !RutasDeAuth.deSesion.contains(ruta)) {
      // RF-01: se intenta refrescar una vez sin perder lo que la persona hacía; si el refresh no vale, se pide reautenticar.
      if (!reintentado && await _refrescar() != null) return _enviar(metodo, ruta, cuerpo, true);
      alVencerSesion();
      throw SesionVencida();
    }
    final cuerpoJson = r.body.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    if (r.statusCode >= 400) {
      final d = cuerpoJson is Map ? (cuerpoJson['detalle'] ?? '').toString() : '';
      throw ErrorDelServidor(r.statusCode, d, reintentarEn: r.statusCode == 429 ? _esperaDe(r.headers) : null);
    }
    return cuerpoJson;
  }
}

final almacenDeTokensProvider = Provider<AlmacenDeTokens>((ref) => AlmacenDeTokens.porPlataforma());

final clienteApiProvider = Provider<ClienteApi>((ref) => ClienteApi(
      base: validarUrlDelProxy(urlDelProxy),
      tokens: ref.watch(almacenDeTokensProvider),
      alVencerSesion: () => ref.read(sesionProvider.notifier).marcarVencida(),
      alCambiarConexion: (v) => ref.read(conexionProvider.notifier).fijar(v),
    ));
