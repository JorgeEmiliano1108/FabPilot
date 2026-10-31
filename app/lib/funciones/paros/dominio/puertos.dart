import 'paro_local.dart';

/// Almacenamiento local de paros. En Android lo implementa Drift sobre SQLite3 Multiple Ciphers; en web no hay persistencia (D-09).
abstract class RepositorioLocalDeParos {
  Future<void> insertar(ParoLocal paro);
  Future<ParoLocal?> obtener(String uuid);
  Future<void> actualizar(ParoLocal paro);
  /// Pendientes de envío y con error, del más antiguo al más nuevo (por `capturedAt`).
  Future<List<ParoLocal>> porEnviar();
  Future<int> contarPorEnviar();
  Future<List<ParoLocal>> recientes({int limite = 50});
}

enum ResultadoDelServidor { creado, duplicado, aRevision }

/// Contrato PROPUESTO con C-03 (aún no existe; HU-13): POST /api/v1/paros/sincronizar/ con {paros:[...]} →
/// {resultados:[{uuid_cliente, estado: creado|duplicado|revision|error, detalle}]}. Ver docs/contratos.
abstract class EnviadorDeParos {
  Future<Map<String, ResultadoDelServidor>> enviar(List<ParoLocal> lote);
}
