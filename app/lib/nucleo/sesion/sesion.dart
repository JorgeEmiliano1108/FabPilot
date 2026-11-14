import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'rol.dart';

enum EstadoSesion { sinIniciar, activa, vencida }

class Sesion {
  const Sesion({this.rol, this.nombre, this.nombrePyme, this.correo, this.estado = EstadoSesion.sinIniciar});
  final Rol? rol;
  final String? nombre;
  final String? nombrePyme; // RF-02: siempre visible. Brecha: C-03 aún no expone un endpoint que lo devuelva (HU-01).
  /// Solo en memoria (nunca en el almacén): lo necesita la reautenticación para verificar la contraseña de la misma cuenta (DT-50).
  final String? correo;
  final EstadoSesion estado;

  bool get autenticada => estado != EstadoSesion.sinIniciar && rol != null;
  Sesion copyWith({EstadoSesion? estado}) => Sesion(rol: rol, nombre: nombre, nombrePyme: nombrePyme, correo: correo, estado: estado ?? this.estado);
}

/// Sesión vencida (RF-01): NO borra el rol ni el contexto; la pantalla en curso se conserva y se muestra el diálogo de reautenticación.
class SesionNotifier extends Notifier<Sesion> {
  @override
  Sesion build() => const Sesion();

  void iniciar({required Rol rol, required String nombre, required String nombrePyme, String? correo}) =>
      state = Sesion(rol: rol, nombre: nombre, nombrePyme: nombrePyme, correo: correo, estado: EstadoSesion.activa);

  void marcarVencida() {
    if (state.autenticada) state = state.copyWith(estado: EstadoSesion.vencida);
  }

  void reautenticada() {
    if (state.autenticada) state = state.copyWith(estado: EstadoSesion.activa);
  }

  void cerrar() => state = const Sesion();
}

final sesionProvider = NotifierProvider<SesionNotifier, Sesion>(SesionNotifier.new);
