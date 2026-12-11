import '../../funciones/paros/dominio/paro_local.dart';
import '../../funciones/paros/dominio/puertos.dart';

/// Envoltorio de sesión sobre la cola local: cada cuenta solo ve y escribe sus paros.
///
/// El teléfono puede pasar de un técnico a otro. El dueño es el correo de la sesión (no la PYME:
/// dos cuentas de la misma empresa también deben aislarse), y nunca viaja a C-03.
class RepositorioPorPropietario implements RepositorioLocalDeParos {
  RepositorioPorPropietario(this._base, this.propietario);
  final RepositorioLocalDeParos _base;
  final String propietario;

  ParoLocal _mio(ParoLocal p) => p.propietario == propietario ? p : p.copyWith(propietario: propietario);

  @override
  Future<void> insertar(ParoLocal paro) => _base.insertar(_mio(paro));

  @override
  Future<ParoLocal?> obtener(String uuid) async {
    final p = await _base.obtener(uuid);
    return p != null && p.propietario == propietario ? p : null;
  }

  @override
  Future<void> actualizar(ParoLocal paro) async {
    // Falla cerrado: si el paro no es de esta sesión, no se toca.
    if (await obtener(paro.uuid) == null) {
      throw StateError('El paro ${paro.uuid} no pertenece a la sesión actual.');
    }
    await _base.actualizar(_mio(paro));
  }

  @override
  Future<List<ParoLocal>> porEnviar() async =>
      (await _base.porEnviar()).where((p) => p.propietario == propietario).toList();

  @override
  Future<int> contarPorEnviar() async => (await porEnviar()).length;

  @override
  Future<List<ParoLocal>> recientes({int limite = 50}) async =>
      (await _base.recientes(limite: limite)).where((p) => p.propietario == propietario).toList();

  /// La caché de solo lectura no es de nadie: se borra al cerrar sesión y se vuelve a pedir.
  @override
  Future<void> limpiarCaches() => _base.limpiarCaches();
}
