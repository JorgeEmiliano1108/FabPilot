/// Modelos de lectura de la demo (P2 a P6). Solo datos ficticios del servidor; ningún dato de una PYME real.
library;

double _n(dynamic v) => v is num ? v.toDouble() : double.tryParse('$v') ?? 0;
double? _nNulo(dynamic v) => v == null ? null : _n(v);
int _i(dynamic v) => v is num ? v.toInt() : int.tryParse('$v') ?? 0;
int? _iNulo(dynamic v) => v == null ? null : _i(v);
DateTime _f(dynamic v) => DateTime.parse('$v').toLocal();

class MaquinaDemo {
  const MaquinaDemo({required this.id, required this.nombre, required this.umbral, required this.puntajeRiesgo, this.alertaActiva});
  final int id;
  final String nombre;
  final double umbral, puntajeRiesgo;
  final int? alertaActiva;

  factory MaquinaDemo.desdeJson(Map<String, dynamic> j) => MaquinaDemo(
        id: _i(j['id']), nombre: '${j['nombre']}', umbral: _n(j['umbral']),
        puntajeRiesgo: _n(j['puntaje_riesgo']), alertaActiva: _iNulo(j['alerta_activa']),
      );
}

class ParoDemo {
  const ParoDemo({required this.id, required this.maquinaId, required this.maquinaNombre, required this.inicio,
    required this.tipo, required this.causa, required this.abierto, this.fin, this.duracionHoras});
  final int id, maquinaId;
  final String maquinaNombre, tipo, causa;
  final DateTime inicio;
  final DateTime? fin;
  final bool abierto;
  final double? duracionHoras;

  factory ParoDemo.desdeJson(Map<String, dynamic> j) => ParoDemo(
        id: _i(j['id']), maquinaId: _i(j['maquina']), maquinaNombre: '${j['maquina_nombre']}',
        inicio: _f(j['inicio']), fin: j['fin'] == null ? null : _f(j['fin']), tipo: '${j['tipo']}',
        causa: '${j['causa']}', abierto: j['abierto'] == true, duracionHoras: _nNulo(j['duracion_horas']),
      );
}

class RepuestoDemo {
  const RepuestoDemo({required this.id, required this.codigo, required this.nombre, required this.precio, required this.cantidad});
  final int id, cantidad;
  final String codigo, nombre;
  final double precio;

  factory RepuestoDemo.desdeJson(Map<String, dynamic> j) => RepuestoDemo(
        id: _i(j['id']), codigo: '${j['codigo']}', nombre: '${j['nombre']}', precio: _n(j['precio']), cantidad: _i(j['cantidad']),
      );
}

class EvidenciaDemo {
  const EvidenciaDemo({required this.id, required this.tipo, required this.referencia, required this.detalle});
  final int id;
  final String tipo, referencia, detalle;

  factory EvidenciaDemo.desdeJson(Map<String, dynamic> j) =>
      EvidenciaDemo(id: _i(j['id']), tipo: '${j['tipo']}', referencia: '${j['referencia']}', detalle: '${j['detalle']}');
}

class DiagnosticoDemo {
  const DiagnosticoDemo({required this.causaProbable, required this.estado});
  final String causaProbable, estado;

  factory DiagnosticoDemo.desdeJson(Map<String, dynamic> j) =>
      DiagnosticoDemo(causaProbable: '${j['causa_probable']}', estado: '${j['estado']}');
}

class AlertaDemo {
  const AlertaDemo({required this.id, required this.codigo, required this.maquinaId, required this.maquinaNombre,
    required this.puntaje, required this.umbral, required this.fecha, required this.estado,
    required this.evidencias, required this.cantidadSugerida, required this.dentroDelLimite,
    this.diagnostico, this.repuesto, this.borradorId});
  final int id, maquinaId, cantidadSugerida;
  final String codigo, maquinaNombre, estado;
  final double puntaje, umbral;
  final DateTime fecha;
  final DiagnosticoDemo? diagnostico;
  final List<EvidenciaDemo> evidencias;
  final RepuestoDemo? repuesto;
  final int? borradorId;
  final bool dentroDelLimite;

  factory AlertaDemo.desdeJson(Map<String, dynamic> j) => AlertaDemo(
        id: _i(j['id']), codigo: '${j['codigo']}', maquinaId: _i(j['maquina']), maquinaNombre: '${j['maquina_nombre']}',
        puntaje: _n(j['puntaje']), umbral: _n(j['umbral']), fecha: _f(j['fecha']), estado: '${j['estado']}',
        diagnostico: j['diagnostico'] is Map ? DiagnosticoDemo.desdeJson(Map<String, dynamic>.from(j['diagnostico'] as Map)) : null,
        evidencias: [for (final e in (j['evidencias'] as List? ?? [])) EvidenciaDemo.desdeJson(Map<String, dynamic>.from(e as Map))],
        repuesto: j['repuesto'] is Map ? RepuestoDemo.desdeJson(Map<String, dynamic>.from(j['repuesto'] as Map)) : null,
        cantidadSugerida: _i(j['cantidad_sugerida']), borradorId: _iNulo(j['borrador_id']), dentroDelLimite: j['dentro_del_limite'] != false,
      );
}

class BorradorDemo {
  const BorradorDemo({required this.id, required this.maquinaNombre, required this.descripcion, required this.cantidad,
    required this.monto, required this.estado, required this.editado, required this.creadoEn,
    this.alertaId, this.repuestoNombre});
  final int id, cantidad;
  final String maquinaNombre, descripcion, estado;
  final double monto;
  final bool editado;
  final DateTime creadoEn;
  final int? alertaId;
  final String? repuestoNombre;

  factory BorradorDemo.desdeJson(Map<String, dynamic> j) => BorradorDemo(
        id: _i(j['id']), maquinaNombre: '${j['maquina_nombre']}', descripcion: '${j['descripcion']}',
        cantidad: _i(j['cantidad']), monto: _n(j['monto']), estado: '${j['estado']}', editado: j['editado'] == true,
        creadoEn: _f(j['creado_en']), alertaId: _iNulo(j['alerta']),
        repuestoNombre: j['repuesto_nombre'] == null ? null : '${j['repuesto_nombre']}',
      );
}

class TendenciaDemo {
  const TendenciaDemo({required this.mes, required this.horas});
  final String mes;
  final double horas;
  factory TendenciaDemo.desdeJson(Map<String, dynamic> j) => TendenciaDemo(mes: '${j['mes']}', horas: _n(j['horas']));
}

class TableroDemo {
  const TableroDemo({required this.sinDatos, required this.mes, this.maquina, this.horas, this.horasAnterior,
    this.precisionAlertas, this.mtbf, this.mttr, this.disponibilidad, this.diasAlertaRepuesto,
    this.aprobadosSinEdicion, this.tendencia = const []});
  final bool sinDatos;
  final String mes;
  final int? maquina;
  final double? horas, horasAnterior, precisionAlertas, mtbf, mttr, disponibilidad, diasAlertaRepuesto, aprobadosSinEdicion;
  final List<TendenciaDemo> tendencia;

  factory TableroDemo.desdeJson(Map<String, dynamic> j) => TableroDemo(
        sinDatos: j['sin_datos'] == true, mes: '${j['mes']}', maquina: _iNulo(j['maquina']),
        horas: _nNulo(j['horas_paro_no_planificado']), horasAnterior: _nNulo(j['horas_paro_no_planificado_anterior']),
        precisionAlertas: _nNulo(j['precision_alertas_pct']), mtbf: _nNulo(j['mtbf_horas']), mttr: _nNulo(j['mttr_horas']),
        disponibilidad: _nNulo(j['disponibilidad_pct']), diasAlertaRepuesto: _nNulo(j['dias_alerta_repuesto']),
        aprobadosSinEdicion: _nNulo(j['borradores_aprobados_sin_edicion_pct']),
        tendencia: [for (final t in (j['tendencia'] as List? ?? [])) TendenciaDemo.desdeJson(Map<String, dynamic>.from(t as Map))],
      );
}
