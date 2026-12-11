/// Un paro registrado en el teléfono (RF-13 [propuesto], Matriz §3.3). Nace con su UUID y su `capturedAt`; el servidor decide el resto.
enum TipoDeParo {
  noPlanificado('no_planificado'),
  planificado('planificado');

  const TipoDeParo(this.codigo);
  final String codigo;
  static TipoDeParo desdeCodigo(String c) => TipoDeParo.values.firstWhere((t) => t.codigo == c);
}

/// DESIGN §6: Pendiente de enviar → Sincronizado, o Error de envío (con Reintentar).
enum EstadoDeEnvio {
  pendiente('pendiente'),
  sincronizado('sincronizado'),
  errorDeEnvio('error');

  const EstadoDeEnvio(this.codigo);
  final String codigo;
  static EstadoDeEnvio desdeCodigo(String c) => EstadoDeEnvio.values.firstWhere((e) => e.codigo == c);
}

/// Límite del contrato para la causa (`docs/contratos/nucleo.openapi.yaml`: `maxLength: 200`).
const int maxCausaDeParo = 200;

class ParoLocal {
  const ParoLocal({
    required this.uuid,
    required this.maquinaId,
    required this.tipo,
    required this.causa,
    required this.inicio,
    this.fin,
    required this.capturedAt,
    this.estado = EstadoDeEnvio.pendiente,
    this.ultimoError,
    this.propietario = '',
  });

  final String uuid;
  final int maquinaId;
  final TipoDeParo tipo;
  final String causa;
  final DateTime inicio;
  final DateTime? fin; // null = abierto (RF-05)
  final DateTime capturedAt; // hora del DISPOSITIVO; el downtime se calcula con ella (Matriz §1.4)
  final EstadoDeEnvio estado;
  final String? ultimoError;
  /// Quién capturó el paro en este teléfono (correo de la sesión). No viaja a C-03:
  /// el servidor identifica a la persona por el token. Sirve para que otra cuenta no lo vea.
  final String propietario;

  bool get abierto => fin == null;

  ParoLocal copyWith({DateTime? fin, EstadoDeEnvio? estado, String? ultimoError, bool borrarError = false, String? propietario}) => ParoLocal(
        uuid: uuid, maquinaId: maquinaId, tipo: tipo, causa: causa, inicio: inicio, capturedAt: capturedAt,
        fin: fin ?? this.fin, estado: estado ?? this.estado, ultimoError: borrarError ? null : (ultimoError ?? this.ultimoError),
        propietario: propietario ?? this.propietario,
      );

  /// Cuerpo que viaja a C-03. El servidor ignora lo que no le toca (API3:2023); la PYME sale del token, nunca de aquí.
  Map<String, Object?> aJson() => {
        'uuid_cliente': uuid,
        'maquina_id': maquinaId,
        'tipo': tipo.codigo,
        'causa': causa,
        'inicio': inicio.toUtc().toIso8601String(),
        'fin': fin?.toUtc().toIso8601String(),
        'captured_at': capturedAt.toUtc().toIso8601String(),
      };
}
