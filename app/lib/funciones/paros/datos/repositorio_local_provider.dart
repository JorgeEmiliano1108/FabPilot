import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../datos/local/base_local.dart';
import '../../../datos/local/clave_de_cifrado.dart';
import '../../../datos/local/repositorio_por_propietario.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../dominio/puertos.dart';

/// La base local se abre una sola vez; el envoltorio por sesión se crea encima.
/// null en web (sin persistencia) y en cualquier plataforma donde no haya base local.
final baseLocalProvider = FutureProvider<RepositorioLocalDeParos?>((ref) => abrirRepositorioLocal(ProveedorDeClaveSegura()));

/// Cola local de la sesión actual. Sin sesión no hay acceso: otra cuenta del mismo teléfono
/// no puede ver, cerrar ni reenviar un paro ajeno (corte 1 del plan de pruebas).
final repositorioLocalProvider = FutureProvider<RepositorioLocalDeParos?>((ref) async {
  final base = await ref.watch(baseLocalProvider.future);
  if (base == null) return null;
  final correo = ref.watch(sesionProvider.select((s) => s.correo));
  if (correo == null || correo.isEmpty) return null;
  // Migración v2 → v3: los paros sin dueño se adoptan una vez, al entrar.
  if (base case final AdoptaParosHuerfanos adopta) await adopta.adoptarHuerfanos(correo);
  return RepositorioPorPropietario(base, correo);
});

/// Limpieza al cerrar sesión: la caché de solo lectura se descarta; los paros se conservan
/// para que su dueño los reencuentre (y los envíe) al volver a entrar.
Future<void> limpiarCachesLocales(WidgetRef ref) async {
  try {
    final repo = await ref.read(repositorioLocalProvider.future);
    await repo?.limpiarCaches();
  } catch (_) {
    // La caché es descartable: si no se puede borrar, el cierre de sesión sigue.
  }
}
