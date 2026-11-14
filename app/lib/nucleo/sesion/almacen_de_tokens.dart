import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Tokens SOLO en el almacén seguro del sistema (MASVS-STORAGE). En web solo hay sesión en memoria (D-09).
abstract class AlmacenDeTokens {
  Future<String?> leerAcceso();
  Future<String?> leerRefresco();
  Future<void> guardar({required String acceso, required String refresco});
  Future<void> borrar();

  static AlmacenDeTokens porPlataforma() => kIsWeb ? AlmacenEnMemoria() : AlmacenSeguro();
}

class AlmacenEnMemoria implements AlmacenDeTokens {
  String? _acceso;
  String? _refresco;
  @override
  Future<String?> leerAcceso() async => _acceso;
  @override
  Future<String?> leerRefresco() async => _refresco;
  @override
  Future<void> guardar({required String acceso, required String refresco}) async {
    _acceso = acceso;
    _refresco = refresco;
  }
  @override
  Future<void> borrar() async {
    _acceso = null;
    _refresco = null;
  }
}

class AlmacenSeguro implements AlmacenDeTokens {
  AlmacenSeguro([FlutterSecureStorage? almacen]) : _a = almacen ?? const FlutterSecureStorage();
  final FlutterSecureStorage _a;
  @override
  Future<String?> leerAcceso() => _a.read(key: 'acceso');
  @override
  Future<String?> leerRefresco() => _a.read(key: 'refresco');
  @override
  Future<void> guardar({required String acceso, required String refresco}) async {
    await _a.write(key: 'acceso', value: acceso);
    await _a.write(key: 'refresco', value: refresco);
  }
  @override
  Future<void> borrar() async {
    await _a.delete(key: 'acceso');
    await _a.delete(key: 'refresco');
  }
}
