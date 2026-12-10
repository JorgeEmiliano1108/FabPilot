import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show ProviderException;
import 'package:package_info_plus/package_info_plus.dart';

import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/sesion.dart';

/// Ruta pública que confirma que el servidor responde, sin credenciales (la misma que el health check de Render).
const rutaDeSalud = '/api/v1/salud';

/// Datos de la build instalada, leídos del APK real: una captura de pantalla dice qué versión falló,
/// aunque el teléfono tenga una APK vieja (la causa más probable de un fallo que solo ocurre en algunos).
class InfoDeLaApp {
  const InfoDeLaApp({required this.version, required this.numeroDeCompilacion, required this.paquete});
  final String version, numeroDeCompilacion, paquete;
  String get etiqueta => '$version ($numeroDeCompilacion)';
}

final infoDeLaAppProvider = FutureProvider<InfoDeLaApp>((ref) async {
  final p = await PackageInfo.fromPlatform();
  return InfoDeLaApp(version: p.version, numeroDeCompilacion: p.buildNumber, paquete: p.packageName);
});

/// Entorno del teléfono para el informe. Es un provider para que las pruebas no dependan de la máquina.
final entornoDelTelefonoProvider = Provider<String>((ref) => Platform.operatingSystemVersion);

/// Host de la base configurada en la build, sin esquema ni puerto. Vacío si la build no lleva `API_URL`.
/// Vive en datos: la presentación nunca toca `urlDelProxy` (lo vigila pruebas/seguridad/sin_infra_en_ui.sh).
String hostDelServidor(String url) {
  final uri = Uri.tryParse(url);
  return uri == null ? '' : uri.host;
}

final servidorDelProxyProvider = Provider<String>((ref) => hostDelServidor(urlDelProxy));

/// En pruebas se fija; en la app es el modo real de la compilación. El detalle técnico del informe
/// solo se muestra en depuración (nunca el cuerpo del servidor ni tipos internos en release).
final modoDeDepuracionProvider = Provider<bool>((ref) => kDebugMode);

/// Resultado de tocar el servidor: la latencia si respondió, o el error exacto que se lanzó.
class ResultadoDeConexion {
  const ResultadoDeConexion.ok(this.latencia) : error = null;
  const ResultadoDeConexion.fallo(this.error) : latencia = null;
  final Duration? latencia;
  final Object? error;
  bool get exito => error == null;
}

class EstadoDeDiagnostico {
  const EstadoDeDiagnostico({this.ultimoError, this.prueba, this.probando = false});
  final Object? ultimoError;
  final ResultadoDeConexion? prueba;
  final bool probando;
}

/// Guarda lo último que falló al entrar y el resultado de la última prueba de conexión.
class DiagnosticoDeAcceso extends Notifier<EstadoDeDiagnostico> {
  @override
  EstadoDeDiagnostico build() {
    // El informe pertenece al acceso en curso: al entrar o salir de una sesión se descarta,
    // para que el último error de un intento anterior no sobreviva al acceso correcto.
    ref.watch(sesionProvider);
    return const EstadoDeDiagnostico();
  }

  void registrarError(Object error) => state = EstadoDeDiagnostico(ultimoError: error, prueba: state.prueba);

  Future<void> probarConexion() async {
    state = EstadoDeDiagnostico(ultimoError: state.ultimoError, prueba: state.prueba, probando: true);
    final reloj = Stopwatch()..start();
    ResultadoDeConexion resultado;
    try {
      await ref.read(clienteApiProvider).get(rutaDeSalud);
      resultado = ResultadoDeConexion.ok(reloj.elapsed);
    } catch (e) {
      // Incluye StateError de una build sin API_URL, fallos de red, TLS, timeouts y 5xx del proxy.
      // Riverpod envuelve el error de un provider que no pudo construirse: se informa la causa real.
      resultado = ResultadoDeConexion.fallo(e is ProviderException ? e.exception : e);
    }
    state = EstadoDeDiagnostico(ultimoError: state.ultimoError, prueba: resultado);
  }
}

final diagnosticoProvider = NotifierProvider<DiagnosticoDeAcceso, EstadoDeDiagnostico>(DiagnosticoDeAcceso.new);
