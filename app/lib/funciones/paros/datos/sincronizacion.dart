import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../hoy/datos/hoy_providers.dart';
import '../dominio/sincronizador.dart';
import 'aviso_de_paro_local.dart';
import 'cola_offline_providers.dart';
import 'paros_notifier.dart';
import 'repositorio_local_provider.dart';

enum ResultadoDeEnvio { enviado, error }

class EstadoDeSincronizacion {
  const EstadoDeSincronizacion({this.enCurso = false, this.progreso, this.resultado});
  final bool enCurso;
  final Progreso? progreso;

  /// Cómo terminó el último envío; la app lo anuncia una vez, esté en la pantalla que esté.
  final ResultadoDeEnvio? resultado;
}

/// Envío de la cola del teléfono (RF-13). Vive fuera de las pantallas: un paro guardado sin conexión
/// sale al reconectar aunque nadie esté mirando Paros.
class SincronizacionDeParos extends Notifier<EstadoDeSincronizacion> {
  @override
  EstadoDeSincronizacion build() => const EstadoDeSincronizacion();

  Future<void> sincronizar() async {
    if (state.enCurso) return;
    state = const EstadoDeSincronizacion(enCurso: true);
    ResultadoDeEnvio? resultado;
    try {
      final repo = await ref.read(repositorioLocalProvider.future);
      if (repo != null) {
        final resumen = await Sincronizador(repo, ref.read(enviadorDeParosProvider))
            .sincronizar(alAvanzar: (p) => state = EstadoDeSincronizacion(enCurso: true, progreso: p));
        ref.invalidate(parosPendientesProvider);
        ref.invalidate(parosProvider);
        ref.invalidate(parosDeMaquinaProvider);
        ref.invalidate(hoyProvider);
        if (resumen.enviados > 0) {
          ref.read(avisoDeParoLocalProvider.notifier).quitar();
          resultado = ResultadoDeEnvio.enviado;
        } else if (resumen.conError > 0) {
          resultado = ResultadoDeEnvio.error;
        }
      }
    } catch (_) {
      resultado = ResultadoDeEnvio.error;
    }
    state = EstadoDeSincronizacion(resultado: resultado);
  }
}

final sincronizacionProvider =
    NotifierProvider<SincronizacionDeParos, EstadoDeSincronizacion>(SincronizacionDeParos.new);
