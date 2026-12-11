// SOLO se importa desde código nativo (Android). La compilación web no debe incluir Drift ni SQLite (D-09).
import 'package:drift/drift.dart';

part 'esquema_drift.g.dart';

/// Paros registrados en el teléfono (RF-13). Nada de alertas, borradores ni órdenes: aprobar exige usuario autenticado (Matriz §6.5).
class ParosPendientes extends Table {
  TextColumn get uuid => text()();
  IntColumn get maquinaId => integer()();
  TextColumn get tipo => text()();
  TextColumn get causa => text()();
  DateTimeColumn get inicio => dateTime()();
  DateTimeColumn get fin => dateTime().nullable()();
  DateTimeColumn get capturedAt => dateTime()();
  TextColumn get estado => text()();
  /// v2: guarda por qué falló el último envío para mostrarlo junto a «Reintentar».
  TextColumn get ultimoError => text().nullable()();
  /// v3: correo de quien capturó el paro. No viaja al servidor; evita que otra cuenta del
  /// mismo teléfono vea, cierre o reenvíe un paro ajeno. Las filas v2 quedan en '' y se adoptan
  /// al abrir la cola por primera vez.
  TextColumn get propietario => text().withDefault(const Constant(''))();

  @override
  Set<Column> get primaryKey => {uuid};
}

/// Caché de solo lectura para elegir máquina sin conexión (Matriz §6.5).
class MaquinasCache extends Table {
  IntColumn get id => integer()();
  TextColumn get nombre => text()();
  RealColumn get umbral => real()();
  @override
  Set<Column> get primaryKey => {id};
}

class CatalogoCache extends Table {
  IntColumn get id => integer()();
  TextColumn get nombre => text()();
  RealColumn get precio => real()();
  @override
  Set<Column> get primaryKey => {id};
}

@DriftDatabase(tables: [ParosPendientes, MaquinasCache, CatalogoCache])
class BaseLocal extends _$BaseLocal {
  BaseLocal(super.e);

  /// Sube una versión por cambio de esquema; cada subida lleva su migración y su prueba (P-U08).
  @override
  int get schemaVersion => 3;

  @override
  MigrationStrategy get migration => MigrationStrategy(
        onCreate: (m) => m.createAll(),
        onUpgrade: (m, de, a) async {
          if (de < 2) await m.addColumn(parosPendientes, parosPendientes.ultimoError);
          if (de < 3) await m.addColumn(parosPendientes, parosPendientes.propietario);
        },
      );
}
