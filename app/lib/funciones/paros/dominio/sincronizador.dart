import '../../../nucleo/red/cliente_api.dart' show SesionVencida, SinConexion;
import 'paro_local.dart';
import 'puertos.dart';

class Progreso {
  const Progreso(this.actual, this.total);
  final int actual, total; // «Enviando 2 de 3» (DESIGN §5)
}

class ResumenDeSincronizacion {
  const ResumenDeSincronizacion({required this.enviados, required this.conError, required this.sinTerminar});
  final int enviados, conError, sinTerminar;
}

/// Envío al reconectar (Matriz §3.3). Cada paro viaja con su UUID: reenviarlo no crea duplicados (P-I05); el servidor prevalece y
/// aplica cierre doble y reloj desfasado. Aquí solo se lleva la cuenta local.
class Sincronizador {
  Sincronizador(this._repo, this._enviador, {this.tamanoDeLote = 1});
  final RepositorioLocalDeParos _repo;
  final EnviadorDeParos _enviador;
  final int tamanoDeLote; // [Supuesto] 1: el progreso avanza por paro y un fallo no arrastra al resto

  bool _enCurso = false;

  Future<ResumenDeSincronizacion> sincronizar({void Function(Progreso)? alAvanzar}) async {
    if (_enCurso) return const ResumenDeSincronizacion(enviados: 0, conError: 0, sinTerminar: 0);
    _enCurso = true;
    try {
      final porEnviar = await _repo.porEnviar();
      var hechos = 0, enviados = 0, conError = 0;
      for (var i = 0; i < porEnviar.length; i += tamanoDeLote) {
        final lote = porEnviar.skip(i).take(tamanoDeLote).toList();
        alAvanzar?.call(Progreso(hechos + 1, porEnviar.length));
        try {
          final resultados = await _enviador.enviar(lote);
          for (final p in lote) {
            final r = resultados[p.uuid];
            if (r == null) {
              await _repo.actualizar(p.copyWith(estado: EstadoDeEnvio.errorDeEnvio, ultimoError: 'El servidor no respondió por este paro.'));
              conError++;
            } else if (r == ResultadoDelServidor.aRevision) {
              // «Revisión» NO significa «llegó»: el servidor no guardó el paro (reloj desfasado o máquina ajena).
              // Marcarlo sincronizado perdería el registro; se deja pendiente con un mensaje accionable.
              await _repo.actualizar(p.copyWith(
                estado: EstadoDeEnvio.errorDeEnvio,
                ultimoError: 'El servidor pidió revisión. Revisa la hora del teléfono y reintenta.',
              ));
              conError++;
            } else {
              await _repo.actualizar(p.copyWith(estado: EstadoDeEnvio.sincronizado, borrarError: true));
              enviados++;
            }
          }
        } on SinConexion {
          return ResumenDeSincronizacion(enviados: enviados, conError: conError, sinTerminar: porEnviar.length - hechos); // seguirán pendientes
        } on SesionVencida {
          return ResumenDeSincronizacion(enviados: enviados, conError: conError, sinTerminar: porEnviar.length - hechos); // reautenticar y reintentar
        } catch (e) {
          for (final p in lote) {
            await _repo.actualizar(p.copyWith(estado: EstadoDeEnvio.errorDeEnvio, ultimoError: 'No se pudo enviar. Toca Reintentar.'));
            conError++;
          }
        }
        hechos += lote.length;
      }
      return ResumenDeSincronizacion(enviados: enviados, conError: conError, sinTerminar: 0);
    } finally {
      _enCurso = false;
    }
  }
}
