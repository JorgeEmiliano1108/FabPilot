// Spike de DP11 / ADR 0003 y pruebas P-S14 (cifrado) y P-U08 (migración n → n+1). Corren en el equipo con el SQLite3 Multiple Ciphers real.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/datos/local/base_local_nativa.dart';
import 'package:mantenimiento_predictivo/datos/local/clave_de_cifrado.dart';
import 'package:mantenimiento_predictivo/datos/local/esquema_drift.dart';
import 'package:mantenimiento_predictivo/datos/local/repositorio_drift.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/paro_local.dart';
import 'package:sqlite3/sqlite3.dart' as crudo;

const secreto = 'CAUSA-SECRETA-NO-DEBE-ESTAR-EN-CLARO';

ParoLocal paro(String id, {String causa = 'Atasco de viruta', DateTime? captured, EstadoDeEnvio estado = EstadoDeEnvio.pendiente}) => ParoLocal(
      uuid: id, maquinaId: 7, tipo: TipoDeParo.noPlanificado, causa: causa, inicio: DateTime.utc(2026, 10, 25, 14), capturedAt: captured ?? DateTime.utc(2026, 10, 25, 14, 30), estado: estado,
    );

void main() {
  late Directory dir;
  late File archivo;
  setUp(() {
    dir = Directory.systemTemp.createTempSync('bd_cifrada_');
    archivo = File('${dir.path}/paros.db');
  });
  tearDown(() => dir.deleteSync(recursive: true));

  group('Cifrado en reposo (D-09, P-S14)', () {
    test('SQLite3 Multiple Ciphers está activo en esta compilación', () {
      final bd = crudo.sqlite3.openInMemory();
      addTearDown(bd.close);
      expect(bd.select('PRAGMA cipher;'), isNotEmpty);
    });

    test('guarda y recupera con la clave, y el archivo NO contiene el texto en claro', () async {
      final clave = generarClave();
      var bd = BaseLocal(ejecutorCifrado(archivo, clave, enSegundoPlano: false));
      await RepositorioDriftDeParos(bd).insertar(paro('u1', causa: secreto));
      await bd.close();

      final bytes = archivo.readAsBytesSync();
      expect(String.fromCharCodes(bytes).contains(secreto), isFalse, reason: 'el archivo debe estar cifrado');
      expect(String.fromCharCodes(bytes).contains('SQLite format 3'), isFalse, reason: 'ni siquiera la cabecera de SQLite en claro');

      bd = BaseLocal(ejecutorCifrado(archivo, clave, enSegundoPlano: false));
      final p = await RepositorioDriftDeParos(bd).obtener('u1');
      expect(p!.causa, secreto);
      await bd.close();
    });

    test('NO se abre sin la clave', () async {
      final bd = BaseLocal(ejecutorCifrado(archivo, generarClave(), enSegundoPlano: false));
      await RepositorioDriftDeParos(bd).insertar(paro('u1'));
      await bd.close();

      final sinClave = crudo.sqlite3.open(archivo.path);
      addTearDown(sinClave.close);
      expect(() => sinClave.select('SELECT * FROM sqlite_master'), throwsA(isA<crudo.SqliteException>()));
    });

    test('NO se abre con una clave equivocada', () async {
      final bd = BaseLocal(ejecutorCifrado(archivo, generarClave(), enSegundoPlano: false));
      await RepositorioDriftDeParos(bd).insertar(paro('u1'));
      await bd.close();
      final mala = BaseLocal(ejecutorCifrado(archivo, generarClave(), enSegundoPlano: false));
      await expectLater(RepositorioDriftDeParos(mala).obtener('u1'), throwsA(anything));
      await mala.close();
    });

    test('la clave es de 256 bits, distinta en cada generación y no contiene comillas (se inserta en el PRAGMA)', () {
      final a = generarClave(), b = generarClave();
      expect(a, isNot(b));
      expect(a.length, greaterThanOrEqualTo(43));
      expect(a, matches(RegExp(r'^[A-Za-z0-9_-]+$')));
    });
  });

  group('Repositorio sobre la base cifrada', () {
    test('porEnviar excluye lo sincronizado y ordena por captured_at; actualizar cambia el estado', () async {
      final bd = BaseLocal(ejecutorCifrado(archivo, generarClave(), enSegundoPlano: false));
      addTearDown(bd.close);
      final repo = RepositorioDriftDeParos(bd);
      await repo.insertar(paro('tarde', captured: DateTime.utc(2026, 10, 25, 16)));
      await repo.insertar(paro('temprano', captured: DateTime.utc(2026, 10, 25, 9)));
      await repo.insertar(paro('listo', estado: EstadoDeEnvio.sincronizado));
      expect((await repo.porEnviar()).map((p) => p.uuid), ['temprano', 'tarde']);
      expect(await repo.contarPorEnviar(), 2);

      await repo.actualizar((await repo.obtener('tarde'))!.copyWith(estado: EstadoDeEnvio.errorDeEnvio, ultimoError: 'No se pudo enviar.'));
      final t = (await repo.obtener('tarde'))!;
      expect((t.estado, t.ultimoError), (EstadoDeEnvio.errorDeEnvio, 'No se pudo enviar.'));
      expect(await repo.contarPorEnviar(), 2, reason: 'un paro con error sigue por enviar');
    });

    test('el UUID es la llave: insertar dos veces el mismo falla (no hay duplicados locales)', () async {
      final bd = BaseLocal(ejecutorCifrado(archivo, generarClave(), enSegundoPlano: false));
      addTearDown(bd.close);
      final repo = RepositorioDriftDeParos(bd);
      await repo.insertar(paro('u1'));
      await expectLater(repo.insertar(paro('u1')), throwsA(anything));
    });
  });

  group('Migración n → n+1 con datos (P-U08)', () {
    test('v1 → v3 conserva los paros, agrega ultimo_error y propietario', () async {
      final clave = generarClave();
      // Base tal como la dejó la versión 1 de la app (sin `ultimo_error` ni `propietario`), cifrada con la misma clave.
      final v1 = crudo.sqlite3.open(archivo.path);
      v1.execute("PRAGMA key = '$clave';");
      v1.execute('''
        CREATE TABLE paros_pendientes (uuid TEXT NOT NULL PRIMARY KEY, maquina_id INTEGER NOT NULL, tipo TEXT NOT NULL, causa TEXT NOT NULL,
          inicio INTEGER NOT NULL, fin INTEGER NULL, captured_at INTEGER NOT NULL, estado TEXT NOT NULL);
        CREATE TABLE maquinas_cache (id INTEGER NOT NULL PRIMARY KEY, nombre TEXT NOT NULL, umbral REAL NOT NULL);
        CREATE TABLE catalogo_cache (id INTEGER NOT NULL PRIMARY KEY, nombre TEXT NOT NULL, precio REAL NOT NULL);
        INSERT INTO paros_pendientes VALUES ('v1-a', 7, 'no_planificado', 'Fuga de aceite', 1793000000, NULL, 1793000100, 'pendiente');
        INSERT INTO paros_pendientes VALUES ('v1-b', 9, 'planificado', 'Cambio de herramienta', 1793000000, 1793003600, 1793000200, 'sincronizado');
        INSERT INTO maquinas_cache VALUES (7, 'Torno CNC 03', 0.70);
      ''');
      v1.execute('PRAGMA user_version = 1;');
      v1.close();

      final bd = BaseLocal(ejecutorCifrado(archivo, clave, enSegundoPlano: false));
      addTearDown(bd.close);
      final repo = RepositorioDriftDeParos(bd);

      final a = (await repo.obtener('v1-a'))!, b = (await repo.obtener('v1-b'))!;
      expect((a.causa, a.maquinaId, a.estado, a.fin, a.ultimoError, a.propietario),
          ('Fuga de aceite', 7, EstadoDeEnvio.pendiente, null, null, ''));
      expect((b.causa, b.estado, b.abierto), ('Cambio de herramienta', EstadoDeEnvio.sincronizado, false));
      expect((await bd.select(bd.maquinasCache).get()).single.nombre, 'Torno CNC 03');

      // Las columnas nuevas funcionan
      await repo.actualizar(a.copyWith(estado: EstadoDeEnvio.errorDeEnvio, ultimoError: 'Sin respuesta.', propietario: 'ana@fab.mx'));
      final actualizado = (await repo.obtener('v1-a'))!;
      expect((actualizado.ultimoError, actualizado.propietario), ('Sin respuesta.', 'ana@fab.mx'));
      expect((await bd.customSelect('PRAGMA user_version;').getSingle()).read<int>('user_version'), 3);
    });
  });
}
