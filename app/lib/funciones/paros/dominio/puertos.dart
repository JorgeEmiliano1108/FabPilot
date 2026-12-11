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
  /// Borra la caché de solo lectura (máquinas y catálogo) al cerrar sesión. Nunca toca los paros.
  Future<void> limpiarCaches();
}

/// Migración v2 → v3: las filas guardadas antes de que existiera el propietario no tienen dueño.
/// Se adoptan por la primera cuenta que abre la cola para no perderlas ni exponerlas.
abstract class AdoptaParosHuerfanos {
  Future<int> adoptarHuerfanos(String propietario);
}

enum ResultadoDelServidor { creado, duplicado, aRevision }

/// Contrato con C-03 (RF-13, WP-08): POST /api/v1/paros/sincronizar/ con {paros:[...]} →
/// {resultados:[{uuid_cliente, id?, estado: creado|duplicado|revision|error, detalle?}]}. El servidor
/// prevalece: `revision` y `error` significan que NO guardó el paro y hay que revisarlo (Matriz §3.3).
abstract class EnviadorDeParos {
  Future<Map<String, ResultadoDelServidor>> enviar(List<ParoLocal> lote);
}
