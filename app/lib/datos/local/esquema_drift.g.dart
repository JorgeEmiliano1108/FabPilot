// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'esquema_drift.dart';

// ignore_for_file: type=lint
class $ParosPendientesTable extends ParosPendientes
    with TableInfo<$ParosPendientesTable, ParosPendiente> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $ParosPendientesTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _uuidMeta = const VerificationMeta('uuid');
  @override
  late final GeneratedColumn<String> uuid = GeneratedColumn<String>(
    'uuid',
    aliasedName,
    false,
    type: DriftSqlType.string,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _maquinaIdMeta = const VerificationMeta(
    'maquinaId',
  );
  @override
  late final GeneratedColumn<int> maquinaId = GeneratedColumn<int>(
    'maquina_id',
    aliasedName,
    false,
    type: DriftSqlType.int,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _tipoMeta = const VerificationMeta('tipo');
  @override
  late final GeneratedColumn<String> tipo = GeneratedColumn<String>(
    'tipo',
    aliasedName,
    false,
    type: DriftSqlType.string,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _causaMeta = const VerificationMeta('causa');
  @override
  late final GeneratedColumn<String> causa = GeneratedColumn<String>(
    'causa',
    aliasedName,
    false,
    type: DriftSqlType.string,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _inicioMeta = const VerificationMeta('inicio');
  @override
  late final GeneratedColumn<DateTime> inicio = GeneratedColumn<DateTime>(
    'inicio',
    aliasedName,
    false,
    type: DriftSqlType.dateTime,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _finMeta = const VerificationMeta('fin');
  @override
  late final GeneratedColumn<DateTime> fin = GeneratedColumn<DateTime>(
    'fin',
    aliasedName,
    true,
    type: DriftSqlType.dateTime,
    requiredDuringInsert: false,
  );
  static const VerificationMeta _capturedAtMeta = const VerificationMeta(
    'capturedAt',
  );
  @override
  late final GeneratedColumn<DateTime> capturedAt = GeneratedColumn<DateTime>(
    'captured_at',
    aliasedName,
    false,
    type: DriftSqlType.dateTime,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _estadoMeta = const VerificationMeta('estado');
  @override
  late final GeneratedColumn<String> estado = GeneratedColumn<String>(
    'estado',
    aliasedName,
    false,
    type: DriftSqlType.string,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _ultimoErrorMeta = const VerificationMeta(
    'ultimoError',
  );
  @override
  late final GeneratedColumn<String> ultimoError = GeneratedColumn<String>(
    'ultimo_error',
    aliasedName,
    true,
    type: DriftSqlType.string,
    requiredDuringInsert: false,
  );
  static const VerificationMeta _propietarioMeta = const VerificationMeta(
    'propietario',
  );
  @override
  late final GeneratedColumn<String> propietario = GeneratedColumn<String>(
    'propietario',
    aliasedName,
    false,
    type: DriftSqlType.string,
    requiredDuringInsert: false,
    defaultValue: const Constant(''),
  );
  @override
  List<GeneratedColumn> get $columns => [
    uuid,
    maquinaId,
    tipo,
    causa,
    inicio,
    fin,
    capturedAt,
    estado,
    ultimoError,
    propietario,
  ];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'paros_pendientes';
  @override
  VerificationContext validateIntegrity(
    Insertable<ParosPendiente> instance, {
    bool isInserting = false,
  }) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('uuid')) {
      context.handle(
        _uuidMeta,
        uuid.isAcceptableOrUnknown(data['uuid']!, _uuidMeta),
      );
    } else if (isInserting) {
      context.missing(_uuidMeta);
    }
    if (data.containsKey('maquina_id')) {
      context.handle(
        _maquinaIdMeta,
        maquinaId.isAcceptableOrUnknown(data['maquina_id']!, _maquinaIdMeta),
      );
    } else if (isInserting) {
      context.missing(_maquinaIdMeta);
    }
    if (data.containsKey('tipo')) {
      context.handle(
        _tipoMeta,
        tipo.isAcceptableOrUnknown(data['tipo']!, _tipoMeta),
      );
    } else if (isInserting) {
      context.missing(_tipoMeta);
    }
    if (data.containsKey('causa')) {
      context.handle(
        _causaMeta,
        causa.isAcceptableOrUnknown(data['causa']!, _causaMeta),
      );
    } else if (isInserting) {
      context.missing(_causaMeta);
    }
    if (data.containsKey('inicio')) {
      context.handle(
        _inicioMeta,
        inicio.isAcceptableOrUnknown(data['inicio']!, _inicioMeta),
      );
    } else if (isInserting) {
      context.missing(_inicioMeta);
    }
    if (data.containsKey('fin')) {
      context.handle(
        _finMeta,
        fin.isAcceptableOrUnknown(data['fin']!, _finMeta),
      );
    }
    if (data.containsKey('captured_at')) {
      context.handle(
        _capturedAtMeta,
        capturedAt.isAcceptableOrUnknown(data['captured_at']!, _capturedAtMeta),
      );
    } else if (isInserting) {
      context.missing(_capturedAtMeta);
    }
    if (data.containsKey('estado')) {
      context.handle(
        _estadoMeta,
        estado.isAcceptableOrUnknown(data['estado']!, _estadoMeta),
      );
    } else if (isInserting) {
      context.missing(_estadoMeta);
    }
    if (data.containsKey('ultimo_error')) {
      context.handle(
        _ultimoErrorMeta,
        ultimoError.isAcceptableOrUnknown(
          data['ultimo_error']!,
          _ultimoErrorMeta,
        ),
      );
    }
    if (data.containsKey('propietario')) {
      context.handle(
        _propietarioMeta,
        propietario.isAcceptableOrUnknown(
          data['propietario']!,
          _propietarioMeta,
        ),
      );
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {uuid};
  @override
  ParosPendiente map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return ParosPendiente(
      uuid: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}uuid'],
      )!,
      maquinaId: attachedDatabase.typeMapping.read(
        DriftSqlType.int,
        data['${effectivePrefix}maquina_id'],
      )!,
      tipo: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}tipo'],
      )!,
      causa: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}causa'],
      )!,
      inicio: attachedDatabase.typeMapping.read(
        DriftSqlType.dateTime,
        data['${effectivePrefix}inicio'],
      )!,
      fin: attachedDatabase.typeMapping.read(
        DriftSqlType.dateTime,
        data['${effectivePrefix}fin'],
      ),
      capturedAt: attachedDatabase.typeMapping.read(
        DriftSqlType.dateTime,
        data['${effectivePrefix}captured_at'],
      )!,
      estado: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}estado'],
      )!,
      ultimoError: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}ultimo_error'],
      ),
      propietario: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}propietario'],
      )!,
    );
  }

  @override
  $ParosPendientesTable createAlias(String alias) {
    return $ParosPendientesTable(attachedDatabase, alias);
  }
}

class ParosPendiente extends DataClass implements Insertable<ParosPendiente> {
  final String uuid;
  final int maquinaId;
  final String tipo;
  final String causa;
  final DateTime inicio;
  final DateTime? fin;
  final DateTime capturedAt;
  final String estado;

  /// v2: guarda por qué falló el último envío para mostrarlo junto a «Reintentar».
  final String? ultimoError;

  /// v3: correo de quien capturó el paro. No viaja al servidor; evita que otra cuenta del
  /// mismo teléfono vea, cierre o reenvíe un paro ajeno. Las filas v2 quedan en '' y se adoptan
  /// al abrir la cola por primera vez.
  final String propietario;
  const ParosPendiente({
    required this.uuid,
    required this.maquinaId,
    required this.tipo,
    required this.causa,
    required this.inicio,
    this.fin,
    required this.capturedAt,
    required this.estado,
    this.ultimoError,
    required this.propietario,
  });
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['uuid'] = Variable<String>(uuid);
    map['maquina_id'] = Variable<int>(maquinaId);
    map['tipo'] = Variable<String>(tipo);
    map['causa'] = Variable<String>(causa);
    map['inicio'] = Variable<DateTime>(inicio);
    if (!nullToAbsent || fin != null) {
      map['fin'] = Variable<DateTime>(fin);
    }
    map['captured_at'] = Variable<DateTime>(capturedAt);
    map['estado'] = Variable<String>(estado);
    if (!nullToAbsent || ultimoError != null) {
      map['ultimo_error'] = Variable<String>(ultimoError);
    }
    map['propietario'] = Variable<String>(propietario);
    return map;
  }

  ParosPendientesCompanion toCompanion(bool nullToAbsent) {
    return ParosPendientesCompanion(
      uuid: Value(uuid),
      maquinaId: Value(maquinaId),
      tipo: Value(tipo),
      causa: Value(causa),
      inicio: Value(inicio),
      fin: fin == null && nullToAbsent ? const Value.absent() : Value(fin),
      capturedAt: Value(capturedAt),
      estado: Value(estado),
      ultimoError: ultimoError == null && nullToAbsent
          ? const Value.absent()
          : Value(ultimoError),
      propietario: Value(propietario),
    );
  }

  factory ParosPendiente.fromJson(
    Map<String, dynamic> json, {
    ValueSerializer? serializer,
  }) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return ParosPendiente(
      uuid: serializer.fromJson<String>(json['uuid']),
      maquinaId: serializer.fromJson<int>(json['maquinaId']),
      tipo: serializer.fromJson<String>(json['tipo']),
      causa: serializer.fromJson<String>(json['causa']),
      inicio: serializer.fromJson<DateTime>(json['inicio']),
      fin: serializer.fromJson<DateTime?>(json['fin']),
      capturedAt: serializer.fromJson<DateTime>(json['capturedAt']),
      estado: serializer.fromJson<String>(json['estado']),
      ultimoError: serializer.fromJson<String?>(json['ultimoError']),
      propietario: serializer.fromJson<String>(json['propietario']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'uuid': serializer.toJson<String>(uuid),
      'maquinaId': serializer.toJson<int>(maquinaId),
      'tipo': serializer.toJson<String>(tipo),
      'causa': serializer.toJson<String>(causa),
      'inicio': serializer.toJson<DateTime>(inicio),
      'fin': serializer.toJson<DateTime?>(fin),
      'capturedAt': serializer.toJson<DateTime>(capturedAt),
      'estado': serializer.toJson<String>(estado),
      'ultimoError': serializer.toJson<String?>(ultimoError),
      'propietario': serializer.toJson<String>(propietario),
    };
  }

  ParosPendiente copyWith({
    String? uuid,
    int? maquinaId,
    String? tipo,
    String? causa,
    DateTime? inicio,
    Value<DateTime?> fin = const Value.absent(),
    DateTime? capturedAt,
    String? estado,
    Value<String?> ultimoError = const Value.absent(),
    String? propietario,
  }) => ParosPendiente(
    uuid: uuid ?? this.uuid,
    maquinaId: maquinaId ?? this.maquinaId,
    tipo: tipo ?? this.tipo,
    causa: causa ?? this.causa,
    inicio: inicio ?? this.inicio,
    fin: fin.present ? fin.value : this.fin,
    capturedAt: capturedAt ?? this.capturedAt,
    estado: estado ?? this.estado,
    ultimoError: ultimoError.present ? ultimoError.value : this.ultimoError,
    propietario: propietario ?? this.propietario,
  );
  ParosPendiente copyWithCompanion(ParosPendientesCompanion data) {
    return ParosPendiente(
      uuid: data.uuid.present ? data.uuid.value : this.uuid,
      maquinaId: data.maquinaId.present ? data.maquinaId.value : this.maquinaId,
      tipo: data.tipo.present ? data.tipo.value : this.tipo,
      causa: data.causa.present ? data.causa.value : this.causa,
      inicio: data.inicio.present ? data.inicio.value : this.inicio,
      fin: data.fin.present ? data.fin.value : this.fin,
      capturedAt: data.capturedAt.present
          ? data.capturedAt.value
          : this.capturedAt,
      estado: data.estado.present ? data.estado.value : this.estado,
      ultimoError: data.ultimoError.present
          ? data.ultimoError.value
          : this.ultimoError,
      propietario: data.propietario.present
          ? data.propietario.value
          : this.propietario,
    );
  }

  @override
  String toString() {
    return (StringBuffer('ParosPendiente(')
          ..write('uuid: $uuid, ')
          ..write('maquinaId: $maquinaId, ')
          ..write('tipo: $tipo, ')
          ..write('causa: $causa, ')
          ..write('inicio: $inicio, ')
          ..write('fin: $fin, ')
          ..write('capturedAt: $capturedAt, ')
          ..write('estado: $estado, ')
          ..write('ultimoError: $ultimoError, ')
          ..write('propietario: $propietario')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(
    uuid,
    maquinaId,
    tipo,
    causa,
    inicio,
    fin,
    capturedAt,
    estado,
    ultimoError,
    propietario,
  );
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is ParosPendiente &&
          other.uuid == this.uuid &&
          other.maquinaId == this.maquinaId &&
          other.tipo == this.tipo &&
          other.causa == this.causa &&
          other.inicio == this.inicio &&
          other.fin == this.fin &&
          other.capturedAt == this.capturedAt &&
          other.estado == this.estado &&
          other.ultimoError == this.ultimoError &&
          other.propietario == this.propietario);
}

class ParosPendientesCompanion extends UpdateCompanion<ParosPendiente> {
  final Value<String> uuid;
  final Value<int> maquinaId;
  final Value<String> tipo;
  final Value<String> causa;
  final Value<DateTime> inicio;
  final Value<DateTime?> fin;
  final Value<DateTime> capturedAt;
  final Value<String> estado;
  final Value<String?> ultimoError;
  final Value<String> propietario;
  final Value<int> rowid;
  const ParosPendientesCompanion({
    this.uuid = const Value.absent(),
    this.maquinaId = const Value.absent(),
    this.tipo = const Value.absent(),
    this.causa = const Value.absent(),
    this.inicio = const Value.absent(),
    this.fin = const Value.absent(),
    this.capturedAt = const Value.absent(),
    this.estado = const Value.absent(),
    this.ultimoError = const Value.absent(),
    this.propietario = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  ParosPendientesCompanion.insert({
    required String uuid,
    required int maquinaId,
    required String tipo,
    required String causa,
    required DateTime inicio,
    this.fin = const Value.absent(),
    required DateTime capturedAt,
    required String estado,
    this.ultimoError = const Value.absent(),
    this.propietario = const Value.absent(),
    this.rowid = const Value.absent(),
  }) : uuid = Value(uuid),
       maquinaId = Value(maquinaId),
       tipo = Value(tipo),
       causa = Value(causa),
       inicio = Value(inicio),
       capturedAt = Value(capturedAt),
       estado = Value(estado);
  static Insertable<ParosPendiente> custom({
    Expression<String>? uuid,
    Expression<int>? maquinaId,
    Expression<String>? tipo,
    Expression<String>? causa,
    Expression<DateTime>? inicio,
    Expression<DateTime>? fin,
    Expression<DateTime>? capturedAt,
    Expression<String>? estado,
    Expression<String>? ultimoError,
    Expression<String>? propietario,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (uuid != null) 'uuid': uuid,
      if (maquinaId != null) 'maquina_id': maquinaId,
      if (tipo != null) 'tipo': tipo,
      if (causa != null) 'causa': causa,
      if (inicio != null) 'inicio': inicio,
      if (fin != null) 'fin': fin,
      if (capturedAt != null) 'captured_at': capturedAt,
      if (estado != null) 'estado': estado,
      if (ultimoError != null) 'ultimo_error': ultimoError,
      if (propietario != null) 'propietario': propietario,
      if (rowid != null) 'rowid': rowid,
    });
  }

  ParosPendientesCompanion copyWith({
    Value<String>? uuid,
    Value<int>? maquinaId,
    Value<String>? tipo,
    Value<String>? causa,
    Value<DateTime>? inicio,
    Value<DateTime?>? fin,
    Value<DateTime>? capturedAt,
    Value<String>? estado,
    Value<String?>? ultimoError,
    Value<String>? propietario,
    Value<int>? rowid,
  }) {
    return ParosPendientesCompanion(
      uuid: uuid ?? this.uuid,
      maquinaId: maquinaId ?? this.maquinaId,
      tipo: tipo ?? this.tipo,
      causa: causa ?? this.causa,
      inicio: inicio ?? this.inicio,
      fin: fin ?? this.fin,
      capturedAt: capturedAt ?? this.capturedAt,
      estado: estado ?? this.estado,
      ultimoError: ultimoError ?? this.ultimoError,
      propietario: propietario ?? this.propietario,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (uuid.present) {
      map['uuid'] = Variable<String>(uuid.value);
    }
    if (maquinaId.present) {
      map['maquina_id'] = Variable<int>(maquinaId.value);
    }
    if (tipo.present) {
      map['tipo'] = Variable<String>(tipo.value);
    }
    if (causa.present) {
      map['causa'] = Variable<String>(causa.value);
    }
    if (inicio.present) {
      map['inicio'] = Variable<DateTime>(inicio.value);
    }
    if (fin.present) {
      map['fin'] = Variable<DateTime>(fin.value);
    }
    if (capturedAt.present) {
      map['captured_at'] = Variable<DateTime>(capturedAt.value);
    }
    if (estado.present) {
      map['estado'] = Variable<String>(estado.value);
    }
    if (ultimoError.present) {
      map['ultimo_error'] = Variable<String>(ultimoError.value);
    }
    if (propietario.present) {
      map['propietario'] = Variable<String>(propietario.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('ParosPendientesCompanion(')
          ..write('uuid: $uuid, ')
          ..write('maquinaId: $maquinaId, ')
          ..write('tipo: $tipo, ')
          ..write('causa: $causa, ')
          ..write('inicio: $inicio, ')
          ..write('fin: $fin, ')
          ..write('capturedAt: $capturedAt, ')
          ..write('estado: $estado, ')
          ..write('ultimoError: $ultimoError, ')
          ..write('propietario: $propietario, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $MaquinasCacheTable extends MaquinasCache
    with TableInfo<$MaquinasCacheTable, MaquinasCacheData> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $MaquinasCacheTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<int> id = GeneratedColumn<int>(
    'id',
    aliasedName,
    false,
    type: DriftSqlType.int,
    requiredDuringInsert: false,
  );
  static const VerificationMeta _nombreMeta = const VerificationMeta('nombre');
  @override
  late final GeneratedColumn<String> nombre = GeneratedColumn<String>(
    'nombre',
    aliasedName,
    false,
    type: DriftSqlType.string,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _umbralMeta = const VerificationMeta('umbral');
  @override
  late final GeneratedColumn<double> umbral = GeneratedColumn<double>(
    'umbral',
    aliasedName,
    false,
    type: DriftSqlType.double,
    requiredDuringInsert: true,
  );
  @override
  List<GeneratedColumn> get $columns => [id, nombre, umbral];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'maquinas_cache';
  @override
  VerificationContext validateIntegrity(
    Insertable<MaquinasCacheData> instance, {
    bool isInserting = false,
  }) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    }
    if (data.containsKey('nombre')) {
      context.handle(
        _nombreMeta,
        nombre.isAcceptableOrUnknown(data['nombre']!, _nombreMeta),
      );
    } else if (isInserting) {
      context.missing(_nombreMeta);
    }
    if (data.containsKey('umbral')) {
      context.handle(
        _umbralMeta,
        umbral.isAcceptableOrUnknown(data['umbral']!, _umbralMeta),
      );
    } else if (isInserting) {
      context.missing(_umbralMeta);
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  MaquinasCacheData map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return MaquinasCacheData(
      id: attachedDatabase.typeMapping.read(
        DriftSqlType.int,
        data['${effectivePrefix}id'],
      )!,
      nombre: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}nombre'],
      )!,
      umbral: attachedDatabase.typeMapping.read(
        DriftSqlType.double,
        data['${effectivePrefix}umbral'],
      )!,
    );
  }

  @override
  $MaquinasCacheTable createAlias(String alias) {
    return $MaquinasCacheTable(attachedDatabase, alias);
  }
}

class MaquinasCacheData extends DataClass
    implements Insertable<MaquinasCacheData> {
  final int id;
  final String nombre;
  final double umbral;
  const MaquinasCacheData({
    required this.id,
    required this.nombre,
    required this.umbral,
  });
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<int>(id);
    map['nombre'] = Variable<String>(nombre);
    map['umbral'] = Variable<double>(umbral);
    return map;
  }

  MaquinasCacheCompanion toCompanion(bool nullToAbsent) {
    return MaquinasCacheCompanion(
      id: Value(id),
      nombre: Value(nombre),
      umbral: Value(umbral),
    );
  }

  factory MaquinasCacheData.fromJson(
    Map<String, dynamic> json, {
    ValueSerializer? serializer,
  }) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return MaquinasCacheData(
      id: serializer.fromJson<int>(json['id']),
      nombre: serializer.fromJson<String>(json['nombre']),
      umbral: serializer.fromJson<double>(json['umbral']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<int>(id),
      'nombre': serializer.toJson<String>(nombre),
      'umbral': serializer.toJson<double>(umbral),
    };
  }

  MaquinasCacheData copyWith({int? id, String? nombre, double? umbral}) =>
      MaquinasCacheData(
        id: id ?? this.id,
        nombre: nombre ?? this.nombre,
        umbral: umbral ?? this.umbral,
      );
  MaquinasCacheData copyWithCompanion(MaquinasCacheCompanion data) {
    return MaquinasCacheData(
      id: data.id.present ? data.id.value : this.id,
      nombre: data.nombre.present ? data.nombre.value : this.nombre,
      umbral: data.umbral.present ? data.umbral.value : this.umbral,
    );
  }

  @override
  String toString() {
    return (StringBuffer('MaquinasCacheData(')
          ..write('id: $id, ')
          ..write('nombre: $nombre, ')
          ..write('umbral: $umbral')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(id, nombre, umbral);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is MaquinasCacheData &&
          other.id == this.id &&
          other.nombre == this.nombre &&
          other.umbral == this.umbral);
}

class MaquinasCacheCompanion extends UpdateCompanion<MaquinasCacheData> {
  final Value<int> id;
  final Value<String> nombre;
  final Value<double> umbral;
  const MaquinasCacheCompanion({
    this.id = const Value.absent(),
    this.nombre = const Value.absent(),
    this.umbral = const Value.absent(),
  });
  MaquinasCacheCompanion.insert({
    this.id = const Value.absent(),
    required String nombre,
    required double umbral,
  }) : nombre = Value(nombre),
       umbral = Value(umbral);
  static Insertable<MaquinasCacheData> custom({
    Expression<int>? id,
    Expression<String>? nombre,
    Expression<double>? umbral,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (nombre != null) 'nombre': nombre,
      if (umbral != null) 'umbral': umbral,
    });
  }

  MaquinasCacheCompanion copyWith({
    Value<int>? id,
    Value<String>? nombre,
    Value<double>? umbral,
  }) {
    return MaquinasCacheCompanion(
      id: id ?? this.id,
      nombre: nombre ?? this.nombre,
      umbral: umbral ?? this.umbral,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<int>(id.value);
    }
    if (nombre.present) {
      map['nombre'] = Variable<String>(nombre.value);
    }
    if (umbral.present) {
      map['umbral'] = Variable<double>(umbral.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('MaquinasCacheCompanion(')
          ..write('id: $id, ')
          ..write('nombre: $nombre, ')
          ..write('umbral: $umbral')
          ..write(')'))
        .toString();
  }
}

class $CatalogoCacheTable extends CatalogoCache
    with TableInfo<$CatalogoCacheTable, CatalogoCacheData> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $CatalogoCacheTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<int> id = GeneratedColumn<int>(
    'id',
    aliasedName,
    false,
    type: DriftSqlType.int,
    requiredDuringInsert: false,
  );
  static const VerificationMeta _nombreMeta = const VerificationMeta('nombre');
  @override
  late final GeneratedColumn<String> nombre = GeneratedColumn<String>(
    'nombre',
    aliasedName,
    false,
    type: DriftSqlType.string,
    requiredDuringInsert: true,
  );
  static const VerificationMeta _precioMeta = const VerificationMeta('precio');
  @override
  late final GeneratedColumn<double> precio = GeneratedColumn<double>(
    'precio',
    aliasedName,
    false,
    type: DriftSqlType.double,
    requiredDuringInsert: true,
  );
  @override
  List<GeneratedColumn> get $columns => [id, nombre, precio];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'catalogo_cache';
  @override
  VerificationContext validateIntegrity(
    Insertable<CatalogoCacheData> instance, {
    bool isInserting = false,
  }) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    }
    if (data.containsKey('nombre')) {
      context.handle(
        _nombreMeta,
        nombre.isAcceptableOrUnknown(data['nombre']!, _nombreMeta),
      );
    } else if (isInserting) {
      context.missing(_nombreMeta);
    }
    if (data.containsKey('precio')) {
      context.handle(
        _precioMeta,
        precio.isAcceptableOrUnknown(data['precio']!, _precioMeta),
      );
    } else if (isInserting) {
      context.missing(_precioMeta);
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  CatalogoCacheData map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return CatalogoCacheData(
      id: attachedDatabase.typeMapping.read(
        DriftSqlType.int,
        data['${effectivePrefix}id'],
      )!,
      nombre: attachedDatabase.typeMapping.read(
        DriftSqlType.string,
        data['${effectivePrefix}nombre'],
      )!,
      precio: attachedDatabase.typeMapping.read(
        DriftSqlType.double,
        data['${effectivePrefix}precio'],
      )!,
    );
  }

  @override
  $CatalogoCacheTable createAlias(String alias) {
    return $CatalogoCacheTable(attachedDatabase, alias);
  }
}

class CatalogoCacheData extends DataClass
    implements Insertable<CatalogoCacheData> {
  final int id;
  final String nombre;
  final double precio;
  const CatalogoCacheData({
    required this.id,
    required this.nombre,
    required this.precio,
  });
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<int>(id);
    map['nombre'] = Variable<String>(nombre);
    map['precio'] = Variable<double>(precio);
    return map;
  }

  CatalogoCacheCompanion toCompanion(bool nullToAbsent) {
    return CatalogoCacheCompanion(
      id: Value(id),
      nombre: Value(nombre),
      precio: Value(precio),
    );
  }

  factory CatalogoCacheData.fromJson(
    Map<String, dynamic> json, {
    ValueSerializer? serializer,
  }) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return CatalogoCacheData(
      id: serializer.fromJson<int>(json['id']),
      nombre: serializer.fromJson<String>(json['nombre']),
      precio: serializer.fromJson<double>(json['precio']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<int>(id),
      'nombre': serializer.toJson<String>(nombre),
      'precio': serializer.toJson<double>(precio),
    };
  }

  CatalogoCacheData copyWith({int? id, String? nombre, double? precio}) =>
      CatalogoCacheData(
        id: id ?? this.id,
        nombre: nombre ?? this.nombre,
        precio: precio ?? this.precio,
      );
  CatalogoCacheData copyWithCompanion(CatalogoCacheCompanion data) {
    return CatalogoCacheData(
      id: data.id.present ? data.id.value : this.id,
      nombre: data.nombre.present ? data.nombre.value : this.nombre,
      precio: data.precio.present ? data.precio.value : this.precio,
    );
  }

  @override
  String toString() {
    return (StringBuffer('CatalogoCacheData(')
          ..write('id: $id, ')
          ..write('nombre: $nombre, ')
          ..write('precio: $precio')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(id, nombre, precio);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is CatalogoCacheData &&
          other.id == this.id &&
          other.nombre == this.nombre &&
          other.precio == this.precio);
}

class CatalogoCacheCompanion extends UpdateCompanion<CatalogoCacheData> {
  final Value<int> id;
  final Value<String> nombre;
  final Value<double> precio;
  const CatalogoCacheCompanion({
    this.id = const Value.absent(),
    this.nombre = const Value.absent(),
    this.precio = const Value.absent(),
  });
  CatalogoCacheCompanion.insert({
    this.id = const Value.absent(),
    required String nombre,
    required double precio,
  }) : nombre = Value(nombre),
       precio = Value(precio);
  static Insertable<CatalogoCacheData> custom({
    Expression<int>? id,
    Expression<String>? nombre,
    Expression<double>? precio,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (nombre != null) 'nombre': nombre,
      if (precio != null) 'precio': precio,
    });
  }

  CatalogoCacheCompanion copyWith({
    Value<int>? id,
    Value<String>? nombre,
    Value<double>? precio,
  }) {
    return CatalogoCacheCompanion(
      id: id ?? this.id,
      nombre: nombre ?? this.nombre,
      precio: precio ?? this.precio,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<int>(id.value);
    }
    if (nombre.present) {
      map['nombre'] = Variable<String>(nombre.value);
    }
    if (precio.present) {
      map['precio'] = Variable<double>(precio.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('CatalogoCacheCompanion(')
          ..write('id: $id, ')
          ..write('nombre: $nombre, ')
          ..write('precio: $precio')
          ..write(')'))
        .toString();
  }
}

abstract class _$BaseLocal extends GeneratedDatabase {
  _$BaseLocal(QueryExecutor e) : super(e);
  $BaseLocalManager get managers => $BaseLocalManager(this);
  late final $ParosPendientesTable parosPendientes = $ParosPendientesTable(
    this,
  );
  late final $MaquinasCacheTable maquinasCache = $MaquinasCacheTable(this);
  late final $CatalogoCacheTable catalogoCache = $CatalogoCacheTable(this);
  @override
  Iterable<TableInfo<Table, Object?>> get allTables =>
      allSchemaEntities.whereType<TableInfo<Table, Object?>>();
  @override
  List<DatabaseSchemaEntity> get allSchemaEntities => [
    parosPendientes,
    maquinasCache,
    catalogoCache,
  ];
}

typedef $$ParosPendientesTableCreateCompanionBuilder =
    ParosPendientesCompanion Function({
      required String uuid,
      required int maquinaId,
      required String tipo,
      required String causa,
      required DateTime inicio,
      Value<DateTime?> fin,
      required DateTime capturedAt,
      required String estado,
      Value<String?> ultimoError,
      Value<String> propietario,
      Value<int> rowid,
    });
typedef $$ParosPendientesTableUpdateCompanionBuilder =
    ParosPendientesCompanion Function({
      Value<String> uuid,
      Value<int> maquinaId,
      Value<String> tipo,
      Value<String> causa,
      Value<DateTime> inicio,
      Value<DateTime?> fin,
      Value<DateTime> capturedAt,
      Value<String> estado,
      Value<String?> ultimoError,
      Value<String> propietario,
      Value<int> rowid,
    });

class $$ParosPendientesTableFilterComposer
    extends Composer<_$BaseLocal, $ParosPendientesTable> {
  $$ParosPendientesTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get uuid => $composableBuilder(
    column: $table.uuid,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<int> get maquinaId => $composableBuilder(
    column: $table.maquinaId,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<String> get tipo => $composableBuilder(
    column: $table.tipo,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<String> get causa => $composableBuilder(
    column: $table.causa,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<DateTime> get inicio => $composableBuilder(
    column: $table.inicio,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<DateTime> get fin => $composableBuilder(
    column: $table.fin,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<DateTime> get capturedAt => $composableBuilder(
    column: $table.capturedAt,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<String> get estado => $composableBuilder(
    column: $table.estado,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<String> get ultimoError => $composableBuilder(
    column: $table.ultimoError,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<String> get propietario => $composableBuilder(
    column: $table.propietario,
    builder: (column) => ColumnFilters(column),
  );
}

class $$ParosPendientesTableOrderingComposer
    extends Composer<_$BaseLocal, $ParosPendientesTable> {
  $$ParosPendientesTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get uuid => $composableBuilder(
    column: $table.uuid,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<int> get maquinaId => $composableBuilder(
    column: $table.maquinaId,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<String> get tipo => $composableBuilder(
    column: $table.tipo,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<String> get causa => $composableBuilder(
    column: $table.causa,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<DateTime> get inicio => $composableBuilder(
    column: $table.inicio,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<DateTime> get fin => $composableBuilder(
    column: $table.fin,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<DateTime> get capturedAt => $composableBuilder(
    column: $table.capturedAt,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<String> get estado => $composableBuilder(
    column: $table.estado,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<String> get ultimoError => $composableBuilder(
    column: $table.ultimoError,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<String> get propietario => $composableBuilder(
    column: $table.propietario,
    builder: (column) => ColumnOrderings(column),
  );
}

class $$ParosPendientesTableAnnotationComposer
    extends Composer<_$BaseLocal, $ParosPendientesTable> {
  $$ParosPendientesTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get uuid =>
      $composableBuilder(column: $table.uuid, builder: (column) => column);

  GeneratedColumn<int> get maquinaId =>
      $composableBuilder(column: $table.maquinaId, builder: (column) => column);

  GeneratedColumn<String> get tipo =>
      $composableBuilder(column: $table.tipo, builder: (column) => column);

  GeneratedColumn<String> get causa =>
      $composableBuilder(column: $table.causa, builder: (column) => column);

  GeneratedColumn<DateTime> get inicio =>
      $composableBuilder(column: $table.inicio, builder: (column) => column);

  GeneratedColumn<DateTime> get fin =>
      $composableBuilder(column: $table.fin, builder: (column) => column);

  GeneratedColumn<DateTime> get capturedAt => $composableBuilder(
    column: $table.capturedAt,
    builder: (column) => column,
  );

  GeneratedColumn<String> get estado =>
      $composableBuilder(column: $table.estado, builder: (column) => column);

  GeneratedColumn<String> get ultimoError => $composableBuilder(
    column: $table.ultimoError,
    builder: (column) => column,
  );

  GeneratedColumn<String> get propietario => $composableBuilder(
    column: $table.propietario,
    builder: (column) => column,
  );
}

class $$ParosPendientesTableTableManager
    extends
        RootTableManager<
          _$BaseLocal,
          $ParosPendientesTable,
          ParosPendiente,
          $$ParosPendientesTableFilterComposer,
          $$ParosPendientesTableOrderingComposer,
          $$ParosPendientesTableAnnotationComposer,
          $$ParosPendientesTableCreateCompanionBuilder,
          $$ParosPendientesTableUpdateCompanionBuilder,
          (
            ParosPendiente,
            BaseReferences<_$BaseLocal, $ParosPendientesTable, ParosPendiente>,
          ),
          ParosPendiente,
          PrefetchHooks Function()
        > {
  $$ParosPendientesTableTableManager(
    _$BaseLocal db,
    $ParosPendientesTable table,
  ) : super(
        TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$ParosPendientesTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$ParosPendientesTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$ParosPendientesTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback:
              ({
                Value<String> uuid = const Value.absent(),
                Value<int> maquinaId = const Value.absent(),
                Value<String> tipo = const Value.absent(),
                Value<String> causa = const Value.absent(),
                Value<DateTime> inicio = const Value.absent(),
                Value<DateTime?> fin = const Value.absent(),
                Value<DateTime> capturedAt = const Value.absent(),
                Value<String> estado = const Value.absent(),
                Value<String?> ultimoError = const Value.absent(),
                Value<String> propietario = const Value.absent(),
                Value<int> rowid = const Value.absent(),
              }) => ParosPendientesCompanion(
                uuid: uuid,
                maquinaId: maquinaId,
                tipo: tipo,
                causa: causa,
                inicio: inicio,
                fin: fin,
                capturedAt: capturedAt,
                estado: estado,
                ultimoError: ultimoError,
                propietario: propietario,
                rowid: rowid,
              ),
          createCompanionCallback:
              ({
                required String uuid,
                required int maquinaId,
                required String tipo,
                required String causa,
                required DateTime inicio,
                Value<DateTime?> fin = const Value.absent(),
                required DateTime capturedAt,
                required String estado,
                Value<String?> ultimoError = const Value.absent(),
                Value<String> propietario = const Value.absent(),
                Value<int> rowid = const Value.absent(),
              }) => ParosPendientesCompanion.insert(
                uuid: uuid,
                maquinaId: maquinaId,
                tipo: tipo,
                causa: causa,
                inicio: inicio,
                fin: fin,
                capturedAt: capturedAt,
                estado: estado,
                ultimoError: ultimoError,
                propietario: propietario,
                rowid: rowid,
              ),
          withReferenceMapper: (p0) => p0
              .map(
                (e) => (
                  e.readTable<$ParosPendientesTable, ParosPendiente>(table),
                  BaseReferences<
                    _$BaseLocal,
                    $ParosPendientesTable,
                    ParosPendiente
                  >(db, table, e),
                ),
              )
              .toList(),
          prefetchHooksCallback: null,
        ),
      );
}

typedef $$ParosPendientesTableProcessedTableManager =
    ProcessedTableManager<
      _$BaseLocal,
      $ParosPendientesTable,
      ParosPendiente,
      $$ParosPendientesTableFilterComposer,
      $$ParosPendientesTableOrderingComposer,
      $$ParosPendientesTableAnnotationComposer,
      $$ParosPendientesTableCreateCompanionBuilder,
      $$ParosPendientesTableUpdateCompanionBuilder,
      (
        ParosPendiente,
        BaseReferences<_$BaseLocal, $ParosPendientesTable, ParosPendiente>,
      ),
      ParosPendiente,
      PrefetchHooks Function()
    >;
typedef $$MaquinasCacheTableCreateCompanionBuilder =
    MaquinasCacheCompanion Function({
      Value<int> id,
      required String nombre,
      required double umbral,
    });
typedef $$MaquinasCacheTableUpdateCompanionBuilder =
    MaquinasCacheCompanion Function({
      Value<int> id,
      Value<String> nombre,
      Value<double> umbral,
    });

class $$MaquinasCacheTableFilterComposer
    extends Composer<_$BaseLocal, $MaquinasCacheTable> {
  $$MaquinasCacheTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<int> get id => $composableBuilder(
    column: $table.id,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<String> get nombre => $composableBuilder(
    column: $table.nombre,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<double> get umbral => $composableBuilder(
    column: $table.umbral,
    builder: (column) => ColumnFilters(column),
  );
}

class $$MaquinasCacheTableOrderingComposer
    extends Composer<_$BaseLocal, $MaquinasCacheTable> {
  $$MaquinasCacheTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<int> get id => $composableBuilder(
    column: $table.id,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<String> get nombre => $composableBuilder(
    column: $table.nombre,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<double> get umbral => $composableBuilder(
    column: $table.umbral,
    builder: (column) => ColumnOrderings(column),
  );
}

class $$MaquinasCacheTableAnnotationComposer
    extends Composer<_$BaseLocal, $MaquinasCacheTable> {
  $$MaquinasCacheTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<int> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get nombre =>
      $composableBuilder(column: $table.nombre, builder: (column) => column);

  GeneratedColumn<double> get umbral =>
      $composableBuilder(column: $table.umbral, builder: (column) => column);
}

class $$MaquinasCacheTableTableManager
    extends
        RootTableManager<
          _$BaseLocal,
          $MaquinasCacheTable,
          MaquinasCacheData,
          $$MaquinasCacheTableFilterComposer,
          $$MaquinasCacheTableOrderingComposer,
          $$MaquinasCacheTableAnnotationComposer,
          $$MaquinasCacheTableCreateCompanionBuilder,
          $$MaquinasCacheTableUpdateCompanionBuilder,
          (
            MaquinasCacheData,
            BaseReferences<_$BaseLocal, $MaquinasCacheTable, MaquinasCacheData>,
          ),
          MaquinasCacheData,
          PrefetchHooks Function()
        > {
  $$MaquinasCacheTableTableManager(_$BaseLocal db, $MaquinasCacheTable table)
    : super(
        TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$MaquinasCacheTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$MaquinasCacheTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$MaquinasCacheTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<int> id = const Value.absent(),
            Value<String> nombre = const Value.absent(),
            Value<double> umbral = const Value.absent(),
          }) => MaquinasCacheCompanion(id: id, nombre: nombre, umbral: umbral),
          createCompanionCallback:
              ({
                Value<int> id = const Value.absent(),
                required String nombre,
                required double umbral,
              }) => MaquinasCacheCompanion.insert(
                id: id,
                nombre: nombre,
                umbral: umbral,
              ),
          withReferenceMapper: (p0) => p0
              .map(
                (e) => (
                  e.readTable<$MaquinasCacheTable, MaquinasCacheData>(table),
                  BaseReferences<
                    _$BaseLocal,
                    $MaquinasCacheTable,
                    MaquinasCacheData
                  >(db, table, e),
                ),
              )
              .toList(),
          prefetchHooksCallback: null,
        ),
      );
}

typedef $$MaquinasCacheTableProcessedTableManager =
    ProcessedTableManager<
      _$BaseLocal,
      $MaquinasCacheTable,
      MaquinasCacheData,
      $$MaquinasCacheTableFilterComposer,
      $$MaquinasCacheTableOrderingComposer,
      $$MaquinasCacheTableAnnotationComposer,
      $$MaquinasCacheTableCreateCompanionBuilder,
      $$MaquinasCacheTableUpdateCompanionBuilder,
      (
        MaquinasCacheData,
        BaseReferences<_$BaseLocal, $MaquinasCacheTable, MaquinasCacheData>,
      ),
      MaquinasCacheData,
      PrefetchHooks Function()
    >;
typedef $$CatalogoCacheTableCreateCompanionBuilder =
    CatalogoCacheCompanion Function({
      Value<int> id,
      required String nombre,
      required double precio,
    });
typedef $$CatalogoCacheTableUpdateCompanionBuilder =
    CatalogoCacheCompanion Function({
      Value<int> id,
      Value<String> nombre,
      Value<double> precio,
    });

class $$CatalogoCacheTableFilterComposer
    extends Composer<_$BaseLocal, $CatalogoCacheTable> {
  $$CatalogoCacheTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<int> get id => $composableBuilder(
    column: $table.id,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<String> get nombre => $composableBuilder(
    column: $table.nombre,
    builder: (column) => ColumnFilters(column),
  );

  ColumnFilters<double> get precio => $composableBuilder(
    column: $table.precio,
    builder: (column) => ColumnFilters(column),
  );
}

class $$CatalogoCacheTableOrderingComposer
    extends Composer<_$BaseLocal, $CatalogoCacheTable> {
  $$CatalogoCacheTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<int> get id => $composableBuilder(
    column: $table.id,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<String> get nombre => $composableBuilder(
    column: $table.nombre,
    builder: (column) => ColumnOrderings(column),
  );

  ColumnOrderings<double> get precio => $composableBuilder(
    column: $table.precio,
    builder: (column) => ColumnOrderings(column),
  );
}

class $$CatalogoCacheTableAnnotationComposer
    extends Composer<_$BaseLocal, $CatalogoCacheTable> {
  $$CatalogoCacheTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<int> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get nombre =>
      $composableBuilder(column: $table.nombre, builder: (column) => column);

  GeneratedColumn<double> get precio =>
      $composableBuilder(column: $table.precio, builder: (column) => column);
}

class $$CatalogoCacheTableTableManager
    extends
        RootTableManager<
          _$BaseLocal,
          $CatalogoCacheTable,
          CatalogoCacheData,
          $$CatalogoCacheTableFilterComposer,
          $$CatalogoCacheTableOrderingComposer,
          $$CatalogoCacheTableAnnotationComposer,
          $$CatalogoCacheTableCreateCompanionBuilder,
          $$CatalogoCacheTableUpdateCompanionBuilder,
          (
            CatalogoCacheData,
            BaseReferences<_$BaseLocal, $CatalogoCacheTable, CatalogoCacheData>,
          ),
          CatalogoCacheData,
          PrefetchHooks Function()
        > {
  $$CatalogoCacheTableTableManager(_$BaseLocal db, $CatalogoCacheTable table)
    : super(
        TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$CatalogoCacheTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$CatalogoCacheTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$CatalogoCacheTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<int> id = const Value.absent(),
            Value<String> nombre = const Value.absent(),
            Value<double> precio = const Value.absent(),
          }) => CatalogoCacheCompanion(id: id, nombre: nombre, precio: precio),
          createCompanionCallback:
              ({
                Value<int> id = const Value.absent(),
                required String nombre,
                required double precio,
              }) => CatalogoCacheCompanion.insert(
                id: id,
                nombre: nombre,
                precio: precio,
              ),
          withReferenceMapper: (p0) => p0
              .map(
                (e) => (
                  e.readTable<$CatalogoCacheTable, CatalogoCacheData>(table),
                  BaseReferences<
                    _$BaseLocal,
                    $CatalogoCacheTable,
                    CatalogoCacheData
                  >(db, table, e),
                ),
              )
              .toList(),
          prefetchHooksCallback: null,
        ),
      );
}

typedef $$CatalogoCacheTableProcessedTableManager =
    ProcessedTableManager<
      _$BaseLocal,
      $CatalogoCacheTable,
      CatalogoCacheData,
      $$CatalogoCacheTableFilterComposer,
      $$CatalogoCacheTableOrderingComposer,
      $$CatalogoCacheTableAnnotationComposer,
      $$CatalogoCacheTableCreateCompanionBuilder,
      $$CatalogoCacheTableUpdateCompanionBuilder,
      (
        CatalogoCacheData,
        BaseReferences<_$BaseLocal, $CatalogoCacheTable, CatalogoCacheData>,
      ),
      CatalogoCacheData,
      PrefetchHooks Function()
    >;

class $BaseLocalManager {
  final _$BaseLocal _db;
  $BaseLocalManager(this._db);
  $$ParosPendientesTableTableManager get parosPendientes =>
      $$ParosPendientesTableTableManager(_db, _db.parosPendientes);
  $$MaquinasCacheTableTableManager get maquinasCache =>
      $$MaquinasCacheTableTableManager(_db, _db.maquinasCache);
  $$CatalogoCacheTableTableManager get catalogoCache =>
      $$CatalogoCacheTableTableManager(_db, _db.catalogoCache);
}
