import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Conversación con el Asistente (AG-03). La hoja de chat no habla con el repositorio de datos (DT-106): pasa por aquí.
class AccionesDeConversacion {
  AccionesDeConversacion(this._ref);
  final Ref _ref;

  Future<ConversacionCreada> crear({required String contextoTipo, required int contextoId, required String pregunta}) =>
      _ref.read(repositorioApiProvider).crearConversacion(contextoTipo: contextoTipo, contextoId: contextoId, pregunta: pregunta);

  Future<void> enviar(int conversacionId, {required String contextoTipo, required int contextoId, required String pregunta}) =>
      _ref.read(repositorioApiProvider).enviarMensaje(conversacionId,
          contextoTipo: contextoTipo, contextoId: contextoId, pregunta: pregunta);

  Future<List<MensajeDeConversacionItem>> mensajes(int conversacionId) => _ref.read(repositorioApiProvider).conversacion(conversacionId);
}

final accionesDeConversacionProvider = Provider((ref) => AccionesDeConversacion(ref));
