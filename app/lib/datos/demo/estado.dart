import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../nucleo/estados/estado_de_pantalla.dart';
import '../../nucleo/red/cliente_api.dart' as red;

/// Traduce el estado de una petición a los cinco casos de pantalla. Sin red se conserva lo ya cargado si lo hay.
EstadoDePantalla<T> estadoDeAsync<T>(AsyncValue<T> valor, {required String mensajeDeError, T? guardado}) => switch (valor) {
      AsyncData(:final value) => ConDatos(value),
      AsyncError(:final error) => error is red.SinConexion
          ? SinConexion(guardado)
          : ErrorDePantalla(mensajeDeError, reintentable: !(error is red.ErrorDelServidor && error.estado >= 400 && error.estado < 500)),
      _ => const Cargando(),
    };
