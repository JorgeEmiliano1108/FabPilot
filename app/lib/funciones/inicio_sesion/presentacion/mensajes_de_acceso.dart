import 'package:flutter/services.dart';
import 'package:flutter_riverpod/misc.dart' show ProviderException;

import '../../../l10n/textos.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/autenticacion.dart';

final _correo = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

/// Validación junto al campo (DESIGN.md P1): el correo con forma de correo. No se valida el dominio: lo decide el servidor.
String? errorDeCorreo(Textos t, String correo) => _correo.hasMatch(correo.trim()) ? null : t.correoInvalido;

String? errorDeContrasena(Textos t, String contrasena) => contrasena.isEmpty ? t.contrasenaVacia : null;

/// Mensaje en lenguaje humano para un fallo de acceso (DU-2). Nunca un código ni cuántos intentos quedan: el servidor responde 401 sin
/// pistas (A07:2025) y 429 solo con `Retry-After`. La hora de desbloqueo se calcula con esa espera; sin ella, no se inventa.
String mensajeDeAcceso(Textos t, Object error, DateTime ahora) => switch (error) {
      CredencialesIncorrectas() => t.credencialesIncorrectas,
      CuentaBloqueada(:final espera) when espera != null => t.cuentaBloqueadaHasta(_hora(ahora.add(espera))),
      CuentaBloqueada() => t.cuentaBloqueada,
      SinConexion() => t.accesoSinConexion,
      TiempoAgotado() => t.servidorDespertando,
      ErrorDeCertificado() => t.servidorNoVerificado,
      // Un 5xx es el servidor caído, reiniciando o despertando: el detalle técnico no ayuda a quien entra.
      ErrorDelServidor(:final estado) when estado >= 500 => t.servidorNoDisponible,
      // El servidor respondió 2xx sin tokens o un cuerpo que no es JSON: la app no puede continuar.
      RespuestaInesperada() || FormatException() => t.respuestaInesperada,
      // El almacén seguro del sistema rechazó guardar los tokens (keystore del teléfono).
      PlatformException() => t.sesionNoGuardada,
      // Riverpod envuelve el error de un provider que no se pudo construir (p. ej. la dirección del proxy vacía):
      // se conserva la causa para no disfrazarla de contraseña mala.
      ProviderException(:final exception) => mensajeDeAcceso(t, exception, ahora),
      // Una build sin la dirección del proxy falla cerrada al construir el cliente: el
      // acceso ni siquiera sale a la red. Decirlo evita que parezca una contraseña mala.
      StateError() => t.appSinConfigurar,
      _ => t.accesoFallido,
    };

String _hora(DateTime d) => '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';
