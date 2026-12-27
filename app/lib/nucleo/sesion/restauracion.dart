import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../red/cliente_api.dart';
import '../red/rutas_de_auth.dart';
import 'rol.dart';
import 'sesion.dart';

/// Restaura la sesión al reiniciar la app usando el refresh guardado en el almacén seguro.
///
/// Falla cerrada: si el servidor rechaza el refresh se borran los tokens; si no hay red,
/// no se borra nada y se entra al inicio de sesión para reintentar más tarde. La app
/// nunca arranca con una sesión a medias.
class RestauracionDeSesion {
  RestauracionDeSesion(this._ref);
  final Ref _ref;

  Future<void> restaurar() async {
    final tokens = _ref.read(almacenDeTokensProvider);
    if (await tokens.leerRefresco() == null) return;
    final api = _ref.read(clienteApiProvider);
    try {
      final acceso = await api.renovarAcceso();
      if (acceso == null) {
        await tokens.borrar();
        return;
      }
      final yo = await api.get(RutasDeAuth.perfil);
      if (yo is! Map) {
        await tokens.borrar();
        return;
      }
      final rol = Rol.desdeCodigo(yo['rol'] as String?);
      if (rol == null) {
        await tokens.borrar();
        return;
      }
      _ref.read(sesionProvider.notifier).iniciar(
            rol: rol,
            nombre: (yo['nombre'] ?? '').toString(),
            nombrePyme: (yo['pyme'] ?? '').toString(),
            correo: await tokens.leerCorreo(),
            asistenteHabilitado: yo['asistente_habilitado'] == true,
            debeCambiarClave: yo['debe_cambiar_clave'] == true,
          );
    } on FalloDeRed {
      // Sin red no se invalida la sesión: los tokens sirven cuando vuelva la conexión.
    } on ErrorDelServidor {
      // El servidor falló o limitó el refresco: tampoco es prueba de que la sesión haya muerto.
    } catch (_) {
      await tokens.borrar();
    }
  }
}

final restauracionDeSesionProvider = Provider((ref) => RestauracionDeSesion(ref));
