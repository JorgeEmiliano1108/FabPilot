import 'package:uuid/uuid.dart';

import 'paro_local.dart';
import 'puertos.dart';

class ErrorDeValidacion implements Exception {
  ErrorDeValidacion(this.campo, this.mensaje);
  final String campo;
  final String mensaje; // se muestra junto al campo (DESIGN §9)
}

/// RF-05 / RF-13: registrar un paro. Valida junto al campo y lo deja en el teléfono, listo para enviarse.
class RegistrarParo {
  RegistrarParo(this._repo, {DateTime Function()? ahora, String Function()? generarUuid})
      : _ahora = ahora ?? DateTime.now,
        _uuid = generarUuid ?? (() => const Uuid().v4());
  final RepositorioLocalDeParos _repo;
  final DateTime Function() _ahora;
  final String Function() _uuid;

  Future<ParoLocal> call({required int? maquinaId, TipoDeParo tipo = TipoDeParo.noPlanificado, required String causa, DateTime? inicio, DateTime? fin}) async {
    if (maquinaId == null) throw ErrorDeValidacion('maquina', 'Elige la máquina.');
    final causaLimpia = causa.trim();
    if (causaLimpia.isEmpty) throw ErrorDeValidacion('causa', 'Escribe la causa del paro.'); // [Supuesto S-2]
    if (causaLimpia.length > maxCausaDeParo) {
      throw ErrorDeValidacion('causa', 'La causa no puede pasar de $maxCausaDeParo caracteres.');
    }
    final ahora = _ahora();
    final desde = inicio ?? ahora; // por defecto, ahora; visible, editable y confirmado por la persona
    if (fin != null && !fin.isAfter(desde)) throw ErrorDeValidacion('fin', 'El fin debe ser posterior al inicio.');
    final paro = ParoLocal(uuid: _uuid(), maquinaId: maquinaId, tipo: tipo, causa: causaLimpia, inicio: desde, fin: fin, capturedAt: ahora);
    await _repo.insertar(paro);
    return paro;
  }
}

/// Cerrar un paro que aún vive solo en el teléfono. Uno ya sincronizado se cierra con conexión (Matriz §3.3: fuera de alcance sin conexión).
class CerrarParoLocal {
  CerrarParoLocal(this._repo, {DateTime Function()? ahora}) : _ahora = ahora ?? DateTime.now;
  final RepositorioLocalDeParos _repo;
  final DateTime Function() _ahora;

  Future<ParoLocal> call(String uuid, {DateTime? fin}) async {
    final paro = await _repo.obtener(uuid);
    if (paro == null) throw ErrorDeValidacion('paro', 'No encontramos ese paro en este teléfono.');
    if (paro.estado == EstadoDeEnvio.sincronizado) throw ErrorDeValidacion('paro', 'Ese paro ya se envió. Ciérralo con conexión.');
    final cierre = fin ?? _ahora();
    if (!cierre.isAfter(paro.inicio)) throw ErrorDeValidacion('fin', 'El fin debe ser posterior al inicio.');
    final cerrado = paro.copyWith(fin: cierre, estado: EstadoDeEnvio.pendiente, borrarError: true);
    await _repo.actualizar(cerrado);
    return cerrado;
  }
}
