import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../red/cliente_api.dart';
import '../sesion/sesion.dart';

/// Última lectura buena por clave, con su hora. Vive en memoria durante la sesión:
/// no es la base cifrada del Técnico, es la caché de lectura del estado sin conexión.
class CacheDeLecturas {
  final _datos = <String, (Object?, DateTime)>{};

  void guardar(String clave, Object? valor, {DateTime? cuando}) =>
      _datos[clave] = (valor, cuando ?? DateTime.now());

  (Object?, DateTime)? leer(String clave) => _datos[clave];

  void limpiar() => _datos.clear();
}

/// Se limpia al cerrar la sesión para que una PYME nunca vea datos de otra.
final cacheDeLecturasProvider = Provider<CacheDeLecturas>((ref) {
  final cache = CacheDeLecturas();
  ref.listen(sesionProvider, (_, siguiente) {
    if (!siguiente.autenticada) cache.limpiar();
  });
  return cache;
});

/// Ejecuta la petición y guarda su resultado. Si falla por falta de red, relanza
/// [SinConexion] con el último dato guardado y su hora; `estadoDesdeAsync` lo
/// convierte en el estado «Sin conexión» con los datos en pantalla.
Future<T> conCache<T>(
  Ref ref,
  String clave,
  Future<T> Function() peticion, {
  DateTime Function()? ahora,
}) async {
  final cache = ref.read(cacheDeLecturasProvider);
  try {
    final dato = await peticion();
    cache.guardar(clave, dato, cuando: (ahora ?? DateTime.now)());
    return dato;
  } on SinConexion {
    final guardado = cache.leer(clave);
    if (guardado == null) rethrow;
    throw SinConexion(guardado.$1, guardado.$2);
  }
}
