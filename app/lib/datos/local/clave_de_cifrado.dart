import 'dart:convert';
import 'dart:math';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// La clave de la base local se genera EN el dispositivo y vive en el almacén seguro del sistema; nunca en el código ni en la base
/// (D-09, MASVS-STORAGE). 256 bits de `Random.secure()`.
abstract class ProveedorDeClave {
  Future<String> obtenerOCrear();
}

String generarClave([Random? azar]) {
  final r = azar ?? Random.secure();
  return base64UrlEncode(List<int>.generate(32, (_) => r.nextInt(256))).replaceAll('=', '');
}

class ProveedorDeClaveSegura implements ProveedorDeClave {
  ProveedorDeClaveSegura([FlutterSecureStorage? almacen]) : _a = almacen ?? const FlutterSecureStorage();
  final FlutterSecureStorage _a;
  static const _llave = 'clave_bd_local';

  @override
  Future<String> obtenerOCrear() async {
    final existente = await _a.read(key: _llave);
    if (existente != null) return existente;
    final nueva = generarClave();
    await _a.write(key: _llave, value: nueva);
    return nueva;
  }
}
