import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Panel operativo del Administrador (R-05, ADR 0042). La página no habla con el repositorio de datos (DT-106).
final componentesPlataformaProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).componentesDeLaPlataforma());
final bitacoraPlataformaProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).bitacoraDeLaPlataforma());
final cuentasPlataformaProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).cuentasDeLaPlataforma());
final pymesProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).pymes());
final eventosPlataformaProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).eventosDeLaPlataforma());
final trazasAsistenteProvider = FutureProvider<List<TrazaAsistente>>(
    (ref) async => (await ref.watch(repositorioApiProvider).trazasDelAsistente())['trazas'] as List<TrazaAsistente>);

/// Acciones del Administrador: comprobar un componente y dar de alta PYMEs, usuarios y máquinas.
class AccionesDelPanel {
  AccionesDelPanel(this._ref);
  final Ref _ref;

  Future<void> comprobarComponente(String nombre) => _ref.read(repositorioApiProvider).comprobarComponente(nombre);

  Future<void> cambiarEstadoDeCuenta(int id, {required bool activa}) async {
    await _ref.read(repositorioApiProvider).cambiarEstadoDeCuenta(id, activa: activa);
    _ref.invalidate(cuentasPlataformaProvider);
  }

  Future<void> restablecerClave(int id, String password) => _ref.read(repositorioApiProvider).restablecerClave(id, password);

  Future<void> crearPyme({required String nombre}) =>
      _ref.read(repositorioApiProvider).crearPyme(nombre: nombre);

  Future<void> crearUsuario({required String email, required String password, required String nombre, required String rol, int? pyme}) =>
      _ref.read(repositorioApiProvider).crearUsuarioPlataforma(email: email, password: password, nombre: nombre, rol: rol, pyme: pyme);

  Future<void> crearMaquina({required int pyme, required String nombre, required String umbral, required String fechaCompra}) =>
      _ref.read(repositorioApiProvider)
          .crearMaquinaPlataforma(pyme: pyme, nombre: nombre, umbral: umbral, fechaCompra: fechaCompra);

  Future<void> cambiarLicencia(int pyme, {required int limiteMaquinas, String? vence}) =>
      _ref.read(repositorioApiProvider).cambiarLicencia(pyme, limiteMaquinas: limiteMaquinas, vence: vence);
}

final accionesDelPanelProvider = Provider((ref) => AccionesDelPanel(ref));
