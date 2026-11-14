import 'dart:async';
import 'dart:convert';
import 'dart:io' show SocketException;

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as h;

import '../sesion/almacen_de_tokens.dart';
import '../sesion/sesion.dart';

/// URL del proxy C-02. Flutter NUNCA llama a un microservicio directo (RNF-01); solo existe esta base.
const urlDelProxy = String.fromEnvironment('API_URL', defaultValue: 'https://10.0.2.2:8443');

class SinConexion implements Exception {}

class SesionVencida implements Exception {}

class ErrorDelServidor implements Exception {
  ErrorDelServidor(this.estado, this.detalle);
  final int estado;
  final String detalle; // texto en lenguaje humano que manda el servidor; nunca se muestran códigos (DESIGN §7)
}

/// Estado de conexión: lo actualiza el cliente al ver fallos de red o respuestas correctas.
class ConexionNotifier extends Notifier<bool> {
  @override
  bool build() => true;
  void fijar(bool enLinea) => state = enLinea;
}

final conexionProvider = NotifierProvider<ConexionNotifier, bool>(ConexionNotifier.new);

/// Acceso y cierre de sesión: un 401 aquí no significa «sesión vencida» (credenciales malas o refresh ya usado).
const _rutasDeSesion = {'/api/v1/auth/token/', '/api/v1/auth/logout/'};

class ClienteApi {
  ClienteApi({required this.base, required this.tokens, required this.alVencerSesion, required this.alCambiarConexion, h.Client? cliente}) : _http = cliente ?? h.Client();
  final String base;
  final AlmacenDeTokens tokens;
  final void Function() alVencerSesion;
  final void Function(bool enLinea) alCambiarConexion;
  final h.Client _http;

  /// Solo rutas bajo /api/: cualquier otra es un error de programación, no una petición.
  Uri _uri(String ruta) {
    if (!ruta.startsWith('/api/')) throw ArgumentError('Flutter solo llama a /api (RNF-01): $ruta');
    return Uri.parse('$base$ruta');
  }

  Future<dynamic> get(String ruta) => _enviar('GET', ruta);
  Future<dynamic> post(String ruta, Object cuerpo) => _enviar('POST', ruta, cuerpo);

  Future<dynamic> _enviar(String metodo, String ruta, [Object? cuerpo]) async {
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
    if (r.statusCode == 401 && !_rutasDeSesion.contains(ruta)) {
      alVencerSesion(); // RF-01: reautenticar SIN perder lo que la persona hacía
      throw SesionVencida();
    }
    final cuerpoJson = r.body.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    if (r.statusCode >= 400) {
      final d = cuerpoJson is Map ? (cuerpoJson['detalle'] ?? '').toString() : '';
      throw ErrorDelServidor(r.statusCode, d);
    }
    return cuerpoJson;
  }
}

final almacenDeTokensProvider = Provider<AlmacenDeTokens>((ref) => AlmacenDeTokens.porPlataforma());

final clienteApiProvider = Provider<ClienteApi>((ref) => ClienteApi(
      base: urlDelProxy,
      tokens: ref.watch(almacenDeTokensProvider),
      alVencerSesion: () => ref.read(sesionProvider.notifier).marcarVencida(),
      alCambiarConexion: (v) => ref.read(conexionProvider.notifier).fijar(v),
    ));
