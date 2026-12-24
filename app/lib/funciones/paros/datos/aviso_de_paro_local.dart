import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Aviso «se guardó en este teléfono» (RF-13): lo escribe la pantalla de registro y lo muestra la lista.
class AvisoDeParoLocal extends Notifier<String?> {
  @override
  String? build() => null;

  void mostrar(String mensaje) => state = mensaje;
  void quitar() => state = null;
}

final avisoDeParoLocalProvider = NotifierProvider<AvisoDeParoLocal, String?>(AvisoDeParoLocal.new);
