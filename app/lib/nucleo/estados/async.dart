import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../red/cliente_api.dart' as api;
import 'estado_de_pantalla.dart';

/// Puente entre `AsyncValue` y el único modelo de estado de pantalla (DESIGN §7).
/// El error se convierte siempre en texto humano: nunca se muestra un código HTTP.
EstadoDePantalla<T> estadoDesdeAsync<T>(AsyncValue<T> valor) {
  // Riverpod 3 mantiene `AsyncLoading` con error cuando no hay datos previos: sin
  // esta comprobación el primer fallo parecería una carga interminable (DESIGN §7).
  if (valor.hasError && valor.error != null) {
    final error = valor.error!;
    // Sin red se degrada con elegancia: si la petición trae el último dato bueno
    // (caché de lectura) o el AsyncValue conserva uno anterior, se muestra con aviso.
    if (error is api.SinConexion) {
      final guardado = error.guardados;
      if (guardado is T) {
        return SinConexion<T>(guardado, actualizadoEn: error.actualizadoEn);
      }
      if (valor.hasValue) {
        return SinConexion<T>(valor.requireValue, actualizadoEn: error.actualizadoEn);
      }
    }
    return ErrorDePantalla<T>(_mensaje(error));
  }
  // Un refresco (pull-to-refresh, invalidate tras una acción) NO borra lo que la
  // persona estaba leyendo: se conserva el último dato mientras llega el nuevo.
  if (valor.isLoading && valor.hasValue) {
    final anterior = valor.requireValue;
    return anterior is List && anterior.isEmpty ? Vacio<T>() : ConDatos(anterior);
  }
  return valor.when(
    data: (d) => d is List && d.isEmpty ? Vacio<T>() : ConDatos(d),
    loading: () => Cargando<T>(),
    error: (e, _) => ErrorDePantalla<T>(_mensaje(e)),
  );
}

String _mensaje(Object e) => mensajeHumano(e);

/// El error de una petición en palabras para la persona (DESIGN §7): nunca un código HTTP.
String mensajeHumano(Object e) => switch (e) {
      api.ErrorDelServidor(:final detalle) => detalle.isEmpty ? 'No pudimos cargar la información.' : detalle,
      api.SinConexion() => 'No hay conexión. Revisa tu red e inténtalo de nuevo.',
      api.TiempoAgotado() => 'El servidor está despertando. Espera un momento e inténtalo de nuevo.',
      api.ErrorDeCertificado() => 'No pudimos verificar el servidor. Revisa la fecha y hora de tu teléfono.',
      api.SesionVencida() => 'Tu sesión venció. Vuelve a entrar para continuar.',
      _ => 'No pudimos cargar la información. Inténtalo de nuevo.',
    };
