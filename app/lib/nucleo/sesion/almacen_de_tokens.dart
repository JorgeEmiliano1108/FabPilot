import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Tokens SOLO en el almacén seguro del sistema (MASVS-STORAGE). En web solo hay sesión en memoria (D-09).
abstract class AlmacenDeTokens {
  Future<String?> leerAcceso();
  Future<String?> leerRefresco();

  /// Correo de la cuenta de la sesión: lo necesita la reautenticación y la restauración al reiniciar.
  Future<String?> leerCorreo();
  Future<void> guardar({required String acceso, required String refresco, String? correo});
  Future<void> borrar();

  static AlmacenDeTokens porPlataforma() => kIsWeb ? AlmacenEnMemoria() : AlmacenSeguro();
}

class AlmacenEnMemoria implements AlmacenDeTokens {
  String? _acceso;
  String? _refresco;
  String? _correo;
  @override
  Future<String?> leerAcceso() async => _acceso;
  @override
  Future<String?> leerRefresco() async => _refresco;
  @override
  Future<String?> leerCorreo() async => _correo;
  @override
  Future<void> guardar({required String acceso, required String refresco, String? correo}) async {
    _acceso = acceso;
    _refresco = refresco;
    if (correo != null) _correo = correo;
  }
  @override
  Future<void> borrar() async {
    _acceso = null;
    _refresco = null;
    _correo = null;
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
  Future<String?> leerCorreo() => _a.read(key: 'correo');
  @override
  Future<void> guardar({required String acceso, required String refresco, String? correo}) async {
    await _a.write(key: 'acceso', value: acceso);
    await _a.write(key: 'refresco', value: refresco);
    if (correo != null) await _a.write(key: 'correo', value: correo);
  }
  @override
  Future<void> borrar() async {
    await _a.delete(key: 'acceso');
    await _a.delete(key: 'refresco');
    await _a.delete(key: 'correo');
  }
}
