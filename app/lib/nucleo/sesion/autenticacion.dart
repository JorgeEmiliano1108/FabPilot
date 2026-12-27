import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../red/cliente_api.dart';
import '../red/rutas_de_auth.dart';
import 'almacen_de_tokens.dart';
import 'rol.dart';
import 'sesion.dart';

/// Correo o contraseña incorrectos. El servidor responde igual para una cuenta que no existe (A07:2025): no se distingue.
class CredencialesIncorrectas implements Exception {}

/// Demasiados intentos fallidos (429). `espera` sale de `Retry-After` si el servidor lo manda (DU-2); el servidor no dice cuántos intentos quedan.
class CuentaBloqueada implements Exception {
  CuentaBloqueada([this.espera]);
  final Duration? espera;
}

/// El servidor respondió algo que la app no entiende (sin tokens o con un rol desconocido): la sesión no se inicia.
class RespuestaInesperada implements Exception {}

/// Acceso, reautenticación y cierre de sesión contra C-03 (RF-01, MASVS-AUTH). La app solo MUESTRA según el rol; Django decide en cada petición.
abstract class ServicioDeAutenticacion {
  Future<void> iniciar(String correo, String contrasena);

  /// Verifica la contraseña de la cuenta de la sesión contra el servidor (DT-50). `false` si no se puede comprobar.
  Future<bool> reautenticar(String contrasena);

  /// Cambia la contraseña propia (DT-144). El servidor cierra las demás sesiones y entrega tokens nuevos.
  Future<void> cambiarContrasena(String actual, String nueva);

  /// Cierra la sesión en el servidor (lista negra del refresh) y borra los tokens locales (DT-51).
  Future<void> cerrar();
}

class ServicioDeAutenticacionHttp implements ServicioDeAutenticacion {
  ServicioDeAutenticacionHttp({required this.api, required this.tokens, required this.leerSesion, required this.sesion});
  final ClienteApi api;
  final AlmacenDeTokens tokens;
  final Sesion Function() leerSesion;
  final SesionNotifier sesion;

  Future<void> _pedirYGuardarTokens(String correo, String contrasena) async {
    final Object? r;
    try {
      r = await api.post(RutasDeAuth.token, {'email': correo, 'password': contrasena});
    } on ErrorDelServidor catch (e) {
      if (e.estado == 401) throw CredencialesIncorrectas();
      if (e.estado == 429) throw CuentaBloqueada(e.reintentarEn);
      rethrow;
    }
    await _guardarPar(r, correo);
  }

  Future<void> _guardarPar(Object? r, String? correo) async {
    final acceso = r is Map ? r['access'] : null;
    final refresco = r is Map ? r['refresh'] : null;
    if (acceso is! String || refresco is! String) throw RespuestaInesperada();
    await tokens.guardar(acceso: acceso, refresco: refresco, correo: correo);
  }

  @override
  Future<void> iniciar(String correo, String contrasena) async {
    await _pedirYGuardarTokens(correo, contrasena);
    try {
      final yo = await api.get(RutasDeAuth.perfil);
      final rol = yo is Map ? Rol.desdeCodigo(yo['rol'] as String?) : null;
      if (yo is! Map || rol == null) throw RespuestaInesperada();
      sesion.iniciar(rol: rol, nombre: (yo['nombre'] ?? '').toString(), nombrePyme: (yo['pyme'] ?? '').toString(), correo: correo,
          asistenteHabilitado: yo['asistente_habilitado'] == true, debeCambiarClave: yo['debe_cambiar_clave'] == true);
    } catch (_) {
      await tokens.borrar(); // sin perfil no hay sesión: no se dejan tokens sueltos
      rethrow;
    }
  }

  @override
  Future<bool> reautenticar(String contrasena) async {
    final correo = leerSesion().correo;
    if (correo == null) return false;
    try {
      await _pedirYGuardarTokens(correo, contrasena);
      return true;
    } on CredencialesIncorrectas {
      return false;
    } on CuentaBloqueada {
      return false;
    } on FalloDeRed {
      // DT-50: sin red, con timeout o con TLS inválido la verificación no procede (falla cerrada).
      return false;
    }
  }

  @override
  Future<void> cambiarContrasena(String actual, String nueva) async {
    final par = await api.post(RutasDeAuth.clave, {'actual': actual, 'nueva': nueva});
    await _guardarPar(par, leerSesion().correo);
    sesion.claveCambiada();
  }

  @override
  Future<void> cerrar() async {
    try {
      final refresco = await tokens.leerRefresco();
      if (refresco != null) await api.post(RutasDeAuth.cierre, {'refresh': refresco});
    } catch (_) {
      // Sin red o con el refresh ya inválido: igual se borra lo local. El refresh vence solo (8 h) si el servidor no se enteró.
    } finally {
      await tokens.borrar();
      sesion.cerrar();
    }
  }
}

final servicioDeAutenticacionProvider = Provider<ServicioDeAutenticacion>((ref) => ServicioDeAutenticacionHttp(
      api: ref.watch(clienteApiProvider),
      tokens: ref.watch(almacenDeTokensProvider),
      leerSesion: () => ref.read(sesionProvider),
      sesion: ref.read(sesionProvider.notifier),
    ));
