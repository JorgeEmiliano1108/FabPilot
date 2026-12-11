import 'package:drift/drift.dart';

import '../../funciones/paros/dominio/paro_local.dart';
import '../../funciones/paros/dominio/puertos.dart';
import 'esquema_drift.dart';

class RepositorioDriftDeParos implements RepositorioLocalDeParos, AdoptaParosHuerfanos {
  RepositorioDriftDeParos(this._db);
  final BaseLocal _db;

  ParoLocal _a(ParosPendiente f) => ParoLocal(
        uuid: f.uuid, maquinaId: f.maquinaId, tipo: TipoDeParo.desdeCodigo(f.tipo), causa: f.causa, inicio: f.inicio, fin: f.fin,
        capturedAt: f.capturedAt, estado: EstadoDeEnvio.desdeCodigo(f.estado), ultimoError: f.ultimoError,
        propietario: f.propietario,
      );

  ParosPendientesCompanion _c(ParoLocal p) => ParosPendientesCompanion(
        uuid: Value(p.uuid), maquinaId: Value(p.maquinaId), tipo: Value(p.tipo.codigo), causa: Value(p.causa), inicio: Value(p.inicio),
        fin: Value(p.fin), capturedAt: Value(p.capturedAt), estado: Value(p.estado.codigo), ultimoError: Value(p.ultimoError),
        propietario: Value(p.propietario),
      );

  @override
  Future<void> insertar(ParoLocal p) => _db.into(_db.parosPendientes).insert(_c(p));

  @override
  Future<ParoLocal?> obtener(String uuid) async {
    final f = await (_db.select(_db.parosPendientes)..where((t) => t.uuid.equals(uuid))).getSingleOrNull();
    return f == null ? null : _a(f);
  }

  @override
  Future<void> actualizar(ParoLocal p) => _db.into(_db.parosPendientes).insertOnConflictUpdate(_c(p));

  @override
  Future<List<ParoLocal>> porEnviar() async {
    final q = _db.select(_db.parosPendientes)
      ..where((t) => t.estado.isNotValue(EstadoDeEnvio.sincronizado.codigo))
      ..orderBy([(t) => OrderingTerm.asc(t.capturedAt)]);
    return (await q.get()).map(_a).toList();
  }

  @override
  Future<int> contarPorEnviar() async => (await porEnviar()).length;

  @override
  Future<List<ParoLocal>> recientes({int limite = 50}) async {
    final q = _db.select(_db.parosPendientes)
      ..orderBy([(t) => OrderingTerm.desc(t.capturedAt)])
      ..limit(limite);
    return (await q.get()).map(_a).toList();
  }

  /// v2 → v3: los paros sin dueño se asignan a la primera cuenta que abre la cola.
  @override
  Future<int> adoptarHuerfanos(String propietario) => (_db.update(_db.parosPendientes)
        ..where((t) => t.propietario.equals('')))
      .write(ParosPendientesCompanion(propietario: Value(propietario)));

  @override
  Future<void> limpiarCaches() async {
    await _db.delete(_db.maquinasCache).go();
    await _db.delete(_db.catalogoCache).go();
  }
}
