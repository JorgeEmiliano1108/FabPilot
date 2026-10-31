import 'dart:io';

import 'package:drift/drift.dart' show QueryExecutor;
import 'package:drift/native.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqlite3/sqlite3.dart';

import '../../funciones/paros/dominio/puertos.dart';
import 'clave_de_cifrado.dart';
import 'esquema_drift.dart';
import 'repositorio_drift.dart';

/// Abre la base cifrada (SQLite3 Multiple Ciphers, ADR 0003). Sin la clave el archivo no se puede leer.
QueryExecutor ejecutorCifrado(File archivo, String clave, {bool enSegundoPlano = true}) {
  void preparar(Database raw) {
    // Si el hook de pubspec no activó sqlite3mc, `PRAGMA cipher` no existe: mejor fallar fuerte que guardar en claro.
    if (raw.select('PRAGMA cipher;').isEmpty) {
      throw StateError('SQLite3 Multiple Ciphers no está activo: revisa `hooks.user_defines.sqlite3.source` en pubspec.yaml.');
    }
    raw.execute("PRAGMA key = '${clave.replaceAll("'", "''")}';");
    // Comprueba que la clave abre el archivo ahora, no en la primera consulta.
    raw.select('SELECT count(*) FROM sqlite_master;');
  }

  return enSegundoPlano ? NativeDatabase.createInBackground(archivo, setup: preparar) : NativeDatabase(archivo, setup: preparar);
}

Future<File> archivoDeLaBase() async => File(p.join((await getApplicationSupportDirectory()).path, 'paros.db'));

/// Punto de entrada en Android: genera o recupera la clave del almacén seguro y devuelve el repositorio.
Future<RepositorioLocalDeParos?> abrirRepositorioLocal(ProveedorDeClave claves) async {
  final base = BaseLocal(ejecutorCifrado(await archivoDeLaBase(), await claves.obtenerOCrear()));
  return RepositorioDriftDeParos(base);
}
