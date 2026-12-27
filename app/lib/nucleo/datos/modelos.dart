// Modelos de solo lectura que cruzan el seam HTTP (C-01 → C-03).
// No conocen Riverpod ni widgets: son el contrato tipado del repositorio.

class MaquinaPanel {
  const MaquinaPanel({
    required this.id, required this.nombre, required this.marca, required this.modelo,
    required this.umbral, required this.nivelDeRiesgo, this.puntaje, this.modo = 'predictivo',
    this.ultimaLectura, this.calidad,
  });
  final int id;
  final String nombre;
  final String marca;
  final String modelo;
  final double umbral;
  final String nivelDeRiesgo; // bajo | medio | alto (CONTEXTO.md)
  /// ADR 0062: `basico` (mantenimiento por fecha de compra) | `predictivo` (con evaluación de riesgo).
  final String modo;
  /// Puntaje de la última Alerta; null si la máquina aún no fue evaluada.
  final double? puntaje;
  /// DT-86: marca de tiempo de la última Lectura que informa C-06; null si nunca hubo o C-06 no respondió.
  final DateTime? ultimaLectura;
  /// ND-03: aceptadas frente a rechazadas de las últimas 24 h; null si C-06 no respondió.
  final CalidadDeMaquina? calidad;

  bool get esModoBasico => modo != 'predictivo';

  /// Máquina muda: está en Modo Predictivo (tiene sensores) pero no hay evidencia de Lecturas ni Puntaje.
  /// Solo tiene sentido en Modo Predictivo; en Modo Básico la ausencia es la propuesta, no un problema.
  bool get esMuda => !esModoBasico && nivelDeRiesgo == 'sin_dato' && ultimaLectura == null && puntaje == null;

  factory MaquinaPanel.fromJson(Map<String, dynamic> j) => MaquinaPanel(
        id: j['id'] as int, nombre: j['nombre'] as String,
        marca: (j['marca'] ?? '').toString(), modelo: (j['modelo'] ?? '').toString(),
        umbral: double.parse(j['umbral'].toString()), nivelDeRiesgo: (j['nivel_de_riesgo'] ?? 'bajo').toString(),
        modo: (j['modo'] ?? 'predictivo').toString(),
        puntaje: j['puntaje'] == null ? null : double.tryParse(j['puntaje'].toString()),
        ultimaLectura: j['ultima_lectura'] == null ? null : DateTime.tryParse(j['ultima_lectura'].toString()),
        calidad: j['calidad'] == null ? null : CalidadDeMaquina.fromJson(Map<String, dynamic>.from(j['calidad'] as Map)),
      );
}

/// ND-03: cifras de calidad de una Máquina en las últimas 24 h. Sin umbral ni semáforo: no hay ADR que los fije.
class CalidadDeMaquina {
  const CalidadDeMaquina({required this.aceptadas, required this.rechazadas, this.motivos = const []});
  final int aceptadas;
  final int rechazadas;
  final List<MotivoDeRechazo> motivos;

  int get total => aceptadas + rechazadas;
  double get porcentajeRechazo => total == 0 ? 0 : rechazadas / total;

  factory CalidadDeMaquina.fromJson(Map<String, dynamic> j) => CalidadDeMaquina(
        aceptadas: (j['aceptadas'] as num?)?.toInt() ?? 0,
        rechazadas: (j['rechazadas'] as num?)?.toInt() ?? 0,
        motivos: (j['motivos'] as List<dynamic>? ?? [])
            .map((m) => MotivoDeRechazo.fromJson(Map<String, dynamic>.from(m as Map))).toList(),
      );
}

class MotivoDeRechazo {
  const MotivoDeRechazo({required this.motivo, required this.conteo});
  final String motivo;
  final int conteo;

  factory MotivoDeRechazo.fromJson(Map<String, dynamic> j) =>
      MotivoDeRechazo(motivo: (j['motivo'] ?? '').toString(), conteo: (j['conteo'] as num?)?.toInt() ?? 0);
}

/// Foto legible de una Evidencia citada (RF-07/S11). El ID se conserva para trazabilidad.
class EvidenciaItem {
  const EvidenciaItem({required this.referencia, required this.tipo, this.resumen = '', this.fecha = '',
      this.fuente = '', this.pagina});
  final String referencia;
  final String tipo;
  final String resumen;
  final String fecha;
  /// F2: Manual aprobado del que sale la cita; vacío en lecturas y paros.
  final String fuente;
  final int? pagina;

  factory EvidenciaItem.fromJson(Map<String, dynamic> j) => EvidenciaItem(
        referencia: (j['referencia'] ?? '').toString(),
        tipo: (j['tipo'] ?? '').toString(),
        resumen: (j['resumen'] ?? '').toString(),
        fecha: (j['fecha'] ?? '').toString(),
        fuente: (j['fuente'] ?? '').toString(),
        pagina: j['pagina'] is int ? j['pagina'] as int : null,
      );
}

class DiagnosticoItem {
  const DiagnosticoItem({
    required this.id, required this.estado, required this.causaProbable,
    this.trazaId = '', this.idsCitados = const [], this.evidenciaDetalle = const [], this.etapa = '',
  });
  final int id;
  final String estado;
  final String causaProbable;
  final String trazaId;
  /// F1: etapa real informada por C-04; solo se muestra mientras está En proceso.
  final String etapa;
  final List<String> idsCitados; // RF-07: Evidencia citada por su ID
  /// Campo aditivo del servidor: si falta, la pantalla cae a los IDs (servidor anterior).
  final List<EvidenciaItem> evidenciaDetalle;

  factory DiagnosticoItem.fromJson(Map<String, dynamic> j) => DiagnosticoItem(
        id: j['id'] as int, estado: j['estado'] as String,
        causaProbable: (j['causa_probable'] ?? '').toString(), trazaId: (j['traza_id'] ?? '').toString(),
        etapa: (j['etapa'] ?? '').toString(),
        idsCitados: (j['evidencia'] as List<dynamic>? ?? []).map((x) => x.toString()).toList(),
        evidenciaDetalle: (j['evidencia_detalle'] as List<dynamic>? ?? [])
            .map((x) => EvidenciaItem.fromJson(Map<String, dynamic>.from(x as Map)))
            .toList(),
      );
}

/// S3: tarea candidata de mantenimiento, revisable por R-04 antes de inyectarla.
class TareaExtraidaItem {
  const TareaExtraidaItem({required this.tarea, required this.cadaCuanto, this.como = '', this.unidad = '',
      this.pagina, this.confianza = 0, this.confirmada = false, this.texto = ''});
  final String tarea;
  final String cadaCuanto;
  final String como;
  final String unidad;
  final int? pagina;
  final double confianza;
  final bool confirmada;
  final String texto;

  factory TareaExtraidaItem.fromJson(Map<String, dynamic> j) => TareaExtraidaItem(
        tarea: (j['tarea'] ?? '').toString(), cadaCuanto: (j['cada_cuanto'] ?? '').toString(),
        como: (j['como'] ?? '').toString(), unidad: (j['unidad'] ?? '').toString(),
        pagina: j['pagina'] as int?, confianza: double.tryParse((j['confianza'] ?? 0).toString()) ?? 0,
        confirmada: j['confirmada'] == true, texto: (j['texto'] ?? '').toString(),
      );

  Map<String, dynamic> aJson() => {
        'tarea': tarea, 'como': como, 'cada_cuanto': cadaCuanto, 'unidad': unidad,
        'pagina': pagina, 'confianza': confianza, 'confirmada': confirmada, 'texto': texto,
      };
}

/// S3: respuesta de la consulta al borrador; nunca es Evidencia ni una acción.
class ConsultaBorrador {
  const ConsultaBorrador({required this.respuesta, required this.citas, required this.estado});
  final String respuesta;
  final List<String> citas;
  final String estado;

  factory ConsultaBorrador.fromJson(Map<String, dynamic> j) => ConsultaBorrador(
        respuesta: (j['respuesta'] ?? '').toString(),
        citas: (j['citas'] as List<dynamic>? ?? []).map((c) => c.toString()).toList(),
        estado: (j['estado'] ?? '').toString(),
      );
}

/// S6: mensaje de la Conversación con el Asistente (ADR 0052).
class MensajeDeConversacionItem {
  const MensajeDeConversacionItem({required this.id, required this.rol, required this.contenido,
      required this.estado, this.citas = const [], this.trazaId = ''});
  final int id;
  final String rol;
  final String contenido;
  final String estado;
  final List<Map<String, dynamic>> citas;
  final String trazaId;

  factory MensajeDeConversacionItem.fromJson(Map<String, dynamic> j) => MensajeDeConversacionItem(
        id: j['id'] as int, rol: (j['rol'] ?? '').toString(), contenido: (j['contenido'] ?? '').toString(),
        estado: (j['estado'] ?? '').toString(),
        citas: (j['citas'] as List<dynamic>? ?? []).map((c) => Map<String, dynamic>.from(c as Map)).toList(),
        trazaId: (j['traza_id'] ?? '').toString(),
      );

  bool get enProceso => estado == 'en_proceso';
  bool get sinEvidencia => estado == 'sin_evidencia_suficiente';
}

/// S6: respuesta al crear una conversación o enviar un mensaje.
class ConversacionCreada {
  const ConversacionCreada({required this.id, required this.mensajeId, required this.estado});
  final int id;
  final int mensajeId;
  final String estado;

  factory ConversacionCreada.fromJson(Map<String, dynamic> j) => ConversacionCreada(
        id: j['id'] as int, mensajeId: j['mensaje_id'] as int, estado: (j['estado'] ?? '').toString(),
      );
}

/// S4: tarea del Plan de mantenimiento, calculada desde conocimiento aprobado.
class TareaDePlanItem {
  const TareaDePlanItem({required this.tarea, required this.cadaCuanto, required this.estado,
      this.fechaSugerida, this.fuente = '', this.pagina, this.origen = ''});
  final String tarea;
  final String cadaCuanto;
  final String estado;
  final String? fechaSugerida;
  final String fuente;
  final int? pagina;
  final String origen;

  factory TareaDePlanItem.fromJson(Map<String, dynamic> j) => TareaDePlanItem(
        tarea: (j['tarea'] ?? '').toString(), cadaCuanto: (j['cada_cuanto'] ?? '').toString(),
        estado: (j['estado'] ?? '').toString(), fechaSugerida: j['fecha_sugerida']?.toString(),
        fuente: (j['fuente'] ?? '').toString(), pagina: j['pagina'] as int?, origen: (j['origen'] ?? '').toString(),
      );
}

/// ADR 0069: la próxima revisión de una Máquina y lo que costaría un paro suyo.
class EstimacionItem {
  const EstimacionItem({required this.id, required this.nombre, required this.base, required this.estado,
      this.fecha, this.fechaCompra, this.costoHoraParo, this.horasEstimadas, this.costoEstimado, this.faltan = const []});
  final int id;
  final String nombre;
  final String base; // ficha | intervalo_por_defecto | fallas
  final String estado; // vencido | proximo | al_dia | sin_fecha_de_compra
  final String? fecha, fechaCompra;
  final double? costoHoraParo, horasEstimadas, costoEstimado;
  final List<String> faltan;

  factory EstimacionItem.fromJson(Map<String, dynamic> j) {
    double? numero(Object? v) => v == null ? null : double.tryParse(v.toString());
    return EstimacionItem(
      id: j['id'] as int, nombre: (j['nombre'] ?? '').toString(),
      base: (j['base'] ?? '').toString(), estado: (j['estado'] ?? '').toString(),
      fecha: j['fecha']?.toString(), fechaCompra: j['fecha_compra']?.toString(),
      costoHoraParo: numero(j['costo_hora_paro']), horasEstimadas: numero(j['horas_estimadas']),
      costoEstimado: numero(j['costo_estimado']),
      faltan: (j['faltan'] as List<dynamic>? ?? []).map((f) => f.toString()).toList(),
    );
  }
}

/// S4: Plan de mantenimiento de una Máquina.
class PlanDeMantenimientoItem {
  const PlanDeMantenimientoItem({required this.maquinaId, required this.maquina, required this.fechaCompra,
      required this.nivelDeRiesgo, required this.estadoGeneral, required this.tareas,
      this.modo = 'predictivo', this.conocimientoAprobado = false});
  final int maquinaId;
  final String maquina;
  final String? fechaCompra;
  final String nivelDeRiesgo;
  final String estadoGeneral;
  final List<TareaDePlanItem> tareas;
  /// ADR 0062: sin sensores el Plan es por fecha de compra; no es un error.
  final String modo;
  final bool conocimientoAprobado;

  bool get esModoBasico => modo != 'predictivo';

  factory PlanDeMantenimientoItem.fromJson(Map<String, dynamic> j) => PlanDeMantenimientoItem(
        maquinaId: j['maquina_id'] as int, maquina: (j['maquina'] ?? '').toString(),
        fechaCompra: j['fecha_compra']?.toString(), nivelDeRiesgo: (j['nivel_de_riesgo'] ?? '').toString(),
        estadoGeneral: (j['estado_general'] ?? '').toString(),
        modo: (j['modo'] ?? 'predictivo').toString(),
        conocimientoAprobado: j['conocimiento_aprobado'] == true,
        tareas: (j['tareas'] as List<dynamic>? ?? [])
            .map((t) => TareaDePlanItem.fromJson(Map<String, dynamic>.from(t as Map))).toList(),
      );
}

/// S1: fuente web pedida por R-04. El worker extrae el Markdown y lo deja pendiente de aprobación.
class IngestaItem {
  const IngestaItem({required this.id, required this.url, required this.marca, required this.modelo,
      required this.estado, this.fuente = '', this.markdown = '', this.hashContenido = ''});
  final int id;
  final String url;
  final String marca;
  final String modelo;
  final String estado;
  final String fuente;
  final String markdown;
  final String hashContenido;

  factory IngestaItem.fromJson(Map<String, dynamic> j) => IngestaItem(
        id: j['id'] as int, url: (j['url'] ?? '').toString(), marca: (j['marca'] ?? '').toString(),
        modelo: (j['modelo'] ?? '').toString(), estado: (j['estado'] ?? '').toString(),
        fuente: (j['fuente'] ?? '').toString(), markdown: (j['markdown'] ?? '').toString(),
        hashContenido: (j['hash_contenido'] ?? '').toString(),
      );
}

/// F3: Manual pendiente de revisión por R-04; el Markdown se muestra antes de decidir.
class ManualItem {
  const ManualItem({required this.id, required this.fuente, required this.marca, required this.modelo,
      required this.url, required this.aprobado, this.markdown = '', this.fechaVerificacion = ''});
  final int id;
  final String fuente;
  final String marca;
  final String modelo;
  final String url;
  final bool aprobado;
  final String markdown;
  final String fechaVerificacion;

  factory ManualItem.fromJson(Map<String, dynamic> j) => ManualItem(
        id: j['id'] as int, fuente: (j['fuente'] ?? '').toString(), marca: (j['marca'] ?? '').toString(),
        modelo: (j['modelo'] ?? '').toString(), url: (j['url'] ?? '').toString(),
        aprobado: j['aprobado'] as bool? ?? false, markdown: (j['markdown'] ?? '').toString(),
        fechaVerificacion: (j['fecha_verificacion'] ?? '').toString(),
      );
}

class MantenimientoItem {
  const MantenimientoItem({required this.tarea, required this.como, required this.cadaCuanto, this.proxima = ''});
  final String tarea;
  final String como;
  final String cadaCuanto;
  /// Fecha calculada por el servidor solo para intervalos de calendario.
  final String proxima;

  factory MantenimientoItem.fromJson(Map<String, dynamic> j) => MantenimientoItem(
        tarea: (j['tarea'] ?? '').toString(),
        como: (j['como'] ?? '').toString(),
        cadaCuanto: (j['cada_cuanto'] ?? '').toString(),
        proxima: (j['proxima'] ?? '').toString(),
      );
}

class FichaTecnicaItem {
  const FichaTecnicaItem({required this.id, required this.nombre, required this.marca, required this.modelo,
                          required this.usoPrevisto, required this.mantenimiento, required this.markdown});
  final int id;
  final String nombre;
  final String marca;
  final String modelo;
  final String usoPrevisto;
  final List<MantenimientoItem> mantenimiento;
  final String markdown;

  factory FichaTecnicaItem.fromJson(Map<String, dynamic> j) => FichaTecnicaItem(
        id: j['id'] as int,
        nombre: (j['nombre'] ?? '').toString(),
        marca: (j['marca'] ?? '').toString(),
        modelo: (j['modelo'] ?? '').toString(),
        usoPrevisto: (j['uso_previsto'] ?? '').toString(),
        mantenimiento: (j['mantenimiento'] as List<dynamic>? ?? [])
            .map((x) => MantenimientoItem.fromJson(Map<String, dynamic>.from(x as Map)))
            .toList(),
        markdown: (j['markdown'] ?? '').toString(),
      );
}

class AlertaItem {
  const AlertaItem({required this.id, required this.maquinaId, this.maquinaNombre = '', required this.puntaje, required this.umbral, required this.creadaEn, this.diagnostico, this.ficha});
  final int id;
  final int maquinaId;
  /// Nombre de la Máquina (UX-02). Puede faltar en un servidor anterior; la pantalla cae al identificador.
  final String maquinaNombre;
  final double puntaje;
  final double umbral;
  final DateTime creadaEn;
  final DiagnosticoItem? diagnostico;
  /// Ficha de modelo aprobada por R-04; null si aún no hay conocimiento curado.
  final FichaTecnicaItem? ficha;

  factory AlertaItem.fromJson(Map<String, dynamic> j) => AlertaItem(
        id: j['id'] as int, maquinaId: j['maquina'] as int,
        maquinaNombre: (j['maquina_nombre'] ?? '').toString(),
        puntaje: double.parse(j['puntaje'].toString()), umbral: double.parse(j['umbral'].toString()),
        creadaEn: DateTime.parse(j['creada_en'] as String),
        diagnostico: j['diagnostico'] is Map ? DiagnosticoItem.fromJson(Map<String, dynamic>.from(j['diagnostico'] as Map)) : null,
        ficha: j['ficha'] is Map ? FichaTecnicaItem.fromJson(Map<String, dynamic>.from(j['ficha'] as Map)) : null,
      );
}

class ParoItem {
  const ParoItem({required this.id, required this.maquinaId, required this.inicio, this.fin, required this.tipo, required this.causa, this.requiereRevision = false});
  final int id;
  final int maquinaId;
  final DateTime inicio;
  final DateTime? fin;
  final String tipo;
  final String causa;
  /// Matriz §3.3: llegó con el reloj desfasado y no cuenta hasta que el Técnico lo confirme.
  final bool requiereRevision;

  factory ParoItem.fromJson(Map<String, dynamic> j) => ParoItem(
        // El historial manda `maquina_id`; consultar, cerrar y revisar un paro mandan `maquina`.
        id: j['id'] as int, maquinaId: (j['maquina_id'] ?? j['maquina']) as int,
        inicio: DateTime.parse(j['inicio'] as String),
        fin: j['fin'] == null ? null : DateTime.parse(j['fin'] as String),
        tipo: j['tipo'] as String, causa: j['causa'] as String,
        requiereRevision: j['requiere_revision'] == true,
      );
}

/// Una página del historial de paros (RF-21). El servidor corta en 100 filas (DT-64) y
/// reporta el total: sin él la app mostraría la primera página como si fuera el historial.
class PaginaDeParos {
  const PaginaDeParos({required this.items, required this.total, this.offset = 0, this.limite = 100});
  final List<ParoItem> items;
  final int total;
  final int offset;
  final int limite;

  /// Filas cargadas hasta ahora (las de esta página y las anteriores).
  int get cargados => offset + items.length;

  /// Una página vacía nunca promete más: evita un «Cargar más» que no avanza.
  bool get hayMas => items.isNotEmpty && cargados < total;

  /// Una página completa en memoria: para dobles de prueba y fuentes que ya tienen todo.
  static PaginaDeParos todo(List<ParoItem> items) => PaginaDeParos(items: items, total: items.length);
}

class ComponenteItem {
  const ComponenteItem({required this.id, required this.nombre, required this.tipo, required this.activo, required this.aprobado, required this.fuente});
  final int id;
  final String nombre;
  final String tipo;
  final bool activo;
  final bool aprobado;
  final String fuente;

  factory ComponenteItem.fromJson(Map<String, dynamic> j) => ComponenteItem(
        id: j['id'] as int, nombre: j['nombre'] as String, tipo: (j['tipo'] ?? '').toString(),
        activo: j['activo'] as bool, aprobado: j['aprobado'] as bool, fuente: (j['fuente'] ?? '').toString(),
      );
}

/// RF-12: notificación de la PYME. `fromJson` nunca confía en el tipo que manda el servidor:
/// ausente o mal casteado se convierte en un valor seguro, nunca en un cast que revienta la pantalla.
class Notificacion {
  const Notificacion({
    required this.id, required this.tipo, required this.titulo,
    required this.cuerpo, required this.leida, required this.creado, this.contexto = const {},
  });
  final int id;
  final String tipo;
  final String titulo;
  final String cuerpo;
  final bool leida;
  final DateTime creado;
  /// S4: contexto seguro derivado por el servidor; nunca la referencia interna.
  final Map<String, dynamic> contexto;

  String get contextoTipo => (contexto['tipo'] ?? '').toString();
  int? get contextoMaquinaId => int.tryParse((contexto['maquina_id'] ?? '').toString());
  int? get contextoAlertaId => int.tryParse((contexto['alerta_id'] ?? '').toString());

  factory Notificacion.fromJson(Map<String, dynamic> j) => Notificacion(
        id: int.tryParse((j['id'] ?? '').toString()) ?? 0,
        tipo: (j['tipo'] ?? '').toString(),
        titulo: (j['titulo'] ?? '').toString(),
        cuerpo: (j['cuerpo'] ?? '').toString(),
        leida: j['leida'] == true,
        creado: DateTime.tryParse((j['creado'] ?? '').toString()) ?? DateTime.fromMillisecondsSinceEpoch(0, isUtc: true),
        contexto: j['contexto'] is Map ? Map<String, dynamic>.from(j['contexto'] as Map) : const {},
      );
}

/// Respuesta de alta de máquina (solo los campos que el servidor devuelve).
class MaquinaCreada {
  const MaquinaCreada({required this.id, required this.nombre, required this.umbral});
  final int id;
  final String nombre;
  final double umbral;

  factory MaquinaCreada.fromJson(Map<String, dynamic> j) => MaquinaCreada(
        id: int.tryParse((j['id'] ?? '').toString()) ?? 0,
        nombre: (j['nombre'] ?? '').toString(),
        umbral: double.tryParse((j['umbral'] ?? '').toString()) ?? 0,
      );
}

/// Empresa que el Administrador elige al dar de alta usuarios y máquinas.
class PymeItem {
  const PymeItem({required this.id, required this.nombre, this.maquinas = 0, this.limiteMaquinas = 0, this.licenciaVence});
  final int id;
  final String nombre;
  /// Licencia (RF-36): Máquinas registradas, cuántas permite y hasta cuándo (`null`: no vence).
  final int maquinas, limiteMaquinas;
  final String? licenciaVence;

  factory PymeItem.fromJson(Map<String, dynamic> j) => PymeItem(
        id: int.tryParse((j['id'] ?? '').toString()) ?? 0,
        nombre: (j['nombre'] ?? '').toString(),
        maquinas: int.tryParse((j['maquinas'] ?? '').toString()) ?? 0,
        limiteMaquinas: int.tryParse((j['limite_maquinas'] ?? '').toString()) ?? 0,
        licenciaVence: j['licencia_vence']?.toString(),
      );
}

/// R-05: una cuenta de la plataforma (DT-135). [propia] marca la de quien mira: esa no se toca desde aquí.
class CuentaDePlataforma {
  const CuentaDePlataforma({required this.id, required this.correo, required this.rol, required this.pyme,
    required this.activa, required this.propia});
  final int id;
  final String correo, rol;
  final String? pyme;
  final bool activa, propia;

  factory CuentaDePlataforma.fromJson(Map<String, dynamic> j) => CuentaDePlataforma(
      id: int.tryParse((j['id'] ?? '').toString()) ?? 0, correo: (j['correo'] ?? '').toString(),
      rol: (j['rol'] ?? '').toString(), pyme: j['pyme']?.toString(),
      activa: j['activo'] == true, propia: j['propia'] == true);
}

/// R-05: ejecución del Asistente de IA. Sin la causa: es dato de negocio de la PYME.
class TrazaAsistente {
  const TrazaAsistente({required this.id, required this.estado, required this.traza,
    required this.evidencias, required this.creado});
  final int id;
  final String estado;
  final String traza;
  final int evidencias;
  final String creado;

  factory TrazaAsistente.fromJson(Map<String, dynamic> j) => TrazaAsistente(
        id: int.tryParse((j['id'] ?? '').toString()) ?? 0,
        estado: (j['estado'] ?? '').toString(), traza: (j['traza'] ?? '').toString(),
        evidencias: int.tryParse((j['evidencias'] ?? '0').toString()) ?? 0,
        creado: (j['creado'] ?? '').toString(),
      );
}

/// R-05: evento o resultado de comprobación de un componente.
class EventoDeComponente {
  const EventoDeComponente({required this.componente, required this.nivel, required this.mensaje,
    this.solicitud = '', this.creado = '', this.estado = '', this.nombre = ''});
  final String componente;
  final String nivel;
  final String mensaje;
  final String solicitud;
  final String creado;
  final String estado;
  final String nombre;

  factory EventoDeComponente.fromJson(Map<String, dynamic> j) => EventoDeComponente(
        componente: (j['componente'] ?? '').toString(),
        nivel: (j['nivel'] ?? '').toString(),
        mensaje: (j['mensaje'] ?? '').toString(),
        solicitud: (j['solicitud'] ?? '').toString(),
        creado: (j['creado'] ?? '').toString(),
        estado: (j['estado'] ?? '').toString(),
        nombre: (j['nombre'] ?? '').toString(),
      );
}

/// R-05: salud de un componente de la plataforma. Sin datos de negocio.
class ComponenteSalud {
  const ComponenteSalud({required this.nombre, required this.estado, required this.detalle});
  final String nombre;
  final String estado; // operativo | degradado | caido
  final String detalle;

  factory ComponenteSalud.fromJson(Map<String, dynamic> j) => ComponenteSalud(
        nombre: (j['nombre'] ?? '').toString(),
        estado: (j['estado'] ?? 'caido').toString(),
        detalle: (j['detalle'] ?? '').toString(),
      );
}

/// R-05: entrada de la bitácora de plataforma, ya enmascarada en el servidor.
class EntradaPlataforma {
  const EntradaPlataforma({required this.accion, required this.referencia, required this.actor, required this.creado});
  final String accion;
  final String referencia;
  final String actor;
  final String creado;

  factory EntradaPlataforma.fromJson(Map<String, dynamic> j) => EntradaPlataforma(
        accion: (j['accion'] ?? '').toString(),
        referencia: (j['referencia'] ?? '').toString(),
        actor: (j['actor'] ?? '').toString(),
        creado: (j['creado'] ?? '').toString(),
      );
}

/// RF-10: indicadores del tablero. `sin_datos` manda sobre los números: sin datos son `null`, no ceros.
class TableroIndicadores {
  const TableroIndicadores({
    required this.sinDatos, required this.mes, required this.horasParo, required this.disponibilidad,
    required this.mtbf, required this.mttr, required this.precision, this.costoParos, this.parosSinCosto = 0,
  });
  final bool sinDatos;
  final String mes;
  final double? horasParo;
  final double? disponibilidad;
  final double? mtbf;
  final double? mttr;
  final double? precision;

  /// ADR 0069: lo que costaron los paros sin planear; los de Máquinas sin costo anotado se cuentan aparte.
  final double? costoParos;
  final int parosSinCosto;

  factory TableroIndicadores.fromJson(Map<String, dynamic> j) => TableroIndicadores(
        costoParos: (j['costo_paros'] as num?)?.toDouble(), parosSinCosto: j['paros_sin_costo'] as int? ?? 0,
        sinDatos: j['sin_datos'] as bool? ?? true,
        mes: (j['mes'] ?? '').toString(),
        horasParo: (j['horas_paro_no_planificado'] as num?)?.toDouble(),
        disponibilidad: (j['disponibilidad_pct'] as num?)?.toDouble(),
        mtbf: (j['mtbf_horas'] as num?)?.toDouble(),
        mttr: (j['mttr_horas'] as num?)?.toDouble(),
        precision: (j['precision_alertas_pct'] as num?)?.toDouble(),
      );
}

/// R-05: log técnico del sistema, ya enmascarado por C-03. Sin datos de negocio.
class LogDeSistema {
  const LogDeSistema({
    required this.id, required this.nivel, required this.componente, this.evento = '',
    required this.mensaje, this.solicitud = '', this.traza = '', required this.creado,
  });
  final int id;
  final String nivel;
  final String componente;
  final String evento;
  final String mensaje;
  final String solicitud;
  final String traza;
  final String creado;

  factory LogDeSistema.fromJson(Map<String, dynamic> j) => LogDeSistema(
        id: int.tryParse((j['id'] ?? '').toString()) ?? 0,
        nivel: (j['nivel'] ?? 'info').toString(),
        componente: (j['componente'] ?? '').toString(),
        evento: (j['evento'] ?? '').toString(),
        mensaje: (j['mensaje'] ?? '').toString(),
        solicitud: (j['solicitud'] ?? '').toString(),
        traza: (j['traza'] ?? '').toString(),
        creado: (j['creado'] ?? '').toString(),
      );
}

/// Un ítem de la Cola «Hoy». El servidor decide el tipo, el orden y la prioridad;
/// la app solo lo pinta y enruta.
class ItemDeHoy {
  const ItemDeHoy({
    required this.tipo,
    required this.id,
    required this.maquinaId,
    required this.maquinaNombre,
    required this.titulo,
    required this.detalle,
    required this.estado,
    required this.creado,
    this.monto,
    this.cantidad,
    this.puntaje,
    this.umbral,
  });

  final String tipo; // alerta | borrador | paro
  final int id, maquinaId;
  final String maquinaNombre, titulo, detalle, estado, creado;
  final double? monto, puntaje, umbral;
  final int? cantidad;

  factory ItemDeHoy.fromJson(Map<String, dynamic> j) => ItemDeHoy(
        tipo: (j['tipo'] ?? '').toString(),
        id: int.tryParse('${j['id']}') ?? 0,
        maquinaId: int.tryParse('${j['maquina_id']}') ?? 0,
        maquinaNombre: (j['maquina_nombre'] ?? '').toString(),
        titulo: (j['titulo'] ?? '').toString(),
        detalle: (j['detalle'] ?? '').toString(),
        estado: (j['estado'] ?? '').toString(),
        creado: (j['creado'] ?? '').toString(),
        monto: double.tryParse('${j['monto']}'),
        cantidad: int.tryParse('${j['cantidad']}'),
        puntaje: double.tryParse('${j['puntaje']}'),
        umbral: double.tryParse('${j['umbral']}'),
      );
}

/// Un grupo de la cola: sus ítems y, si el servidor no pudo calcularlo, su error.
/// El error es local al grupo: la pantalla sigue mostrando los otros.
class GrupoDeHoy {
  const GrupoDeHoy({required this.items, this.error});
  final List<ItemDeHoy> items;
  final String? error;

  bool get vacio => error == null && items.isEmpty;

  factory GrupoDeHoy.fromJson(dynamic j) {
    if (j is! Map) return const GrupoDeHoy(items: []);
    final filas = (j['items'] as List<dynamic>? ?? const [])
        .whereType<Map>()
        .map((x) => ItemDeHoy.fromJson(Map<String, dynamic>.from(x)))
        .toList();
    return GrupoDeHoy(items: filas, error: j['error']?.toString());
  }
}

/// Respuesta completa de `GET /api/v1/hoy/`.
class ColaDeHoy {
  const ColaDeHoy({required this.decision, required this.operacion, required this.analisis,
      this.mantenimiento = const GrupoDeHoy(items: [])});
  final GrupoDeHoy decision, operacion, analisis, mantenimiento;

  static const vacia = ColaDeHoy(
    decision: GrupoDeHoy(items: []),
    operacion: GrupoDeHoy(items: []),
    analisis: GrupoDeHoy(items: []),
    mantenimiento: GrupoDeHoy(items: []),
  );

  bool get hayError =>
      decision.error != null || operacion.error != null || analisis.error != null || mantenimiento.error != null;

  bool get todoVacio => decision.vacio && operacion.vacio && analisis.vacio && mantenimiento.vacio;

  factory ColaDeHoy.fromJson(Map<String, dynamic> j) {
    final grupos = j['grupos'] is Map ? Map<String, dynamic>.from(j['grupos'] as Map) : const <String, dynamic>{};
    return ColaDeHoy(
      decision: GrupoDeHoy.fromJson(grupos['decision']),
      operacion: GrupoDeHoy.fromJson(grupos['operacion']),
      mantenimiento: GrupoDeHoy.fromJson(grupos['mantenimiento']),
      analisis: GrupoDeHoy.fromJson(grupos['analisis']),
    );
  }
}

class EntradaBitacoraItem {
  const EntradaBitacoraItem({
    required this.id,
    this.maquinaId,
    this.maquinaNombre,
    this.tipo = 'sistema',
    required this.accion,
    this.actorTipo = '',
    this.actorNombre = '',
    this.referencia = '',
    required this.creado,
  });
  final int id;
  final int? maquinaId;
  final String? maquinaNombre;
  final String tipo;
  final String accion;
  final String actorTipo;
  final String actorNombre;
  final String referencia;
  final DateTime creado;

  factory EntradaBitacoraItem.fromJson(Map<String, dynamic> j) => EntradaBitacoraItem(
        id: j['id'] as int,
        maquinaId: j['maquina'] as int?,
        maquinaNombre: j['maquina_nombre'] as String?,
        tipo: (j['tipo'] ?? 'sistema') as String,
        accion: j['accion'] as String,
        actorTipo: (j['actor_tipo'] ?? '') as String,
        actorNombre: (j['actor_nombre'] ?? '') as String,
        referencia: (j['referencia'] ?? '') as String,
        creado: DateTime.parse(j['creado'] as String),
      );
}

/// RF-35: una recomendación tal como la lee el administrador de la aplicación: sin nombre ni correo de quien la escribió.
class RecomendacionItem {
  const RecomendacionItem({required this.id, required this.texto, required this.pyme, required this.rol, required this.creado});
  final int id;
  final String texto, pyme, rol;
  final DateTime creado;

  factory RecomendacionItem.fromJson(Map<String, dynamic> j) => RecomendacionItem(
        id: int.tryParse((j['id'] ?? '').toString()) ?? 0,
        texto: (j['texto'] ?? '').toString(),
        pyme: (j['pyme'] ?? '').toString(),
        rol: (j['rol'] ?? '').toString(),
        creado: DateTime.tryParse((j['creado'] ?? '').toString()) ?? DateTime.fromMillisecondsSinceEpoch(0, isUtc: true),
      );
}

class PaginaDeRecomendaciones {
  const PaginaDeRecomendaciones({required this.items, required this.total});
  final List<RecomendacionItem> items;
  final int total;
}
