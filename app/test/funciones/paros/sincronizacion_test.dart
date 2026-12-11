import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/paro_local.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/puertos.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/registrar_paro.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/sincronizador.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';

class RepoEnMemoria implements RepositorioLocalDeParos {
  final datos = <String, ParoLocal>{};
  @override
  Future<void> insertar(ParoLocal p) async => datos[p.uuid] = p;
  @override
  Future<ParoLocal?> obtener(String uuid) async => datos[uuid];
  @override
  Future<void> actualizar(ParoLocal p) async => datos[p.uuid] = p;
  @override
  Future<List<ParoLocal>> porEnviar() async =>
      (datos.values.where((p) => p.estado != EstadoDeEnvio.sincronizado).toList()..sort((a, b) => a.capturedAt.compareTo(b.capturedAt)));
  @override
  Future<int> contarPorEnviar() async => (await porEnviar()).length;
  @override
  Future<List<ParoLocal>> recientes({int limite = 50}) async => datos.values.toList();
  @override
  Future<void> limpiarCaches() async {}
}

class EnviadorFalso implements EnviadorDeParos {
  final vistos = <String>[];
  Object? falla; // excepción a lanzar
  Set<String> fallanEstos = {};
  Map<String, ResultadoDelServidor> respuestaFija = {};
  @override
  Future<Map<String, ResultadoDelServidor>> enviar(List<ParoLocal> lote) async {
    vistos.addAll(lote.map((p) => p.uuid));
    if (falla != null) throw falla!;
    if (lote.any((p) => fallanEstos.contains(p.uuid))) throw StateError('x');
    return {for (final p in lote) p.uuid: respuestaFija[p.uuid] ?? ResultadoDelServidor.creado};
  }
}

void main() {
  final t0 = DateTime.utc(2026, 10, 25, 14, 30);
  var n = 0;
  late RepoEnMemoria repo;
  late RegistrarParo registrar;

  setUp(() {
    n = 0;
    repo = RepoEnMemoria();
    registrar = RegistrarParo(repo, ahora: () => t0.add(Duration(minutes: n)), generarUuid: () => 'uuid-${++n}');
  });

  group('Registrar un paro (RF-05, CQ-04)', () {
    test('valores por defecto: tipo No planificado, inicio = ahora, abierto, pendiente de envío, con UUID y captured_at', () async {
      final p = await registrar(maquinaId: 7, causa: ' Atasco de viruta ');
      expect((p.tipo, p.inicio, p.fin, p.estado, p.causa), (TipoDeParo.noPlanificado, t0, null, EstadoDeEnvio.pendiente, 'Atasco de viruta'));
      expect((p.uuid, p.capturedAt, p.abierto), ('uuid-1', t0, true));
      expect(await repo.contarPorEnviar(), 1);
    });

    test('rechaza fin anterior o igual al inicio, junto al campo', () async {
      for (final fin in [t0.subtract(const Duration(minutes: 1)), t0]) {
        await expectLater(registrar(maquinaId: 7, causa: 'x', fin: fin), throwsA(isA<ErrorDeValidacion>().having((e) => e.mensaje, 'mensaje', 'El fin debe ser posterior al inicio.').having((e) => e.campo, 'campo', 'fin')));
      }
      expect(repo.datos, isEmpty, reason: 'un paro inválido no se guarda');
    });

    test('exige máquina y causa', () async {
      await expectLater(registrar(maquinaId: null, causa: 'x'), throwsA(isA<ErrorDeValidacion>().having((e) => e.campo, 'campo', 'maquina')));
      await expectLater(registrar(maquinaId: 7, causa: '   '), throwsA(isA<ErrorDeValidacion>().having((e) => e.campo, 'campo', 'causa')));
    });

    test('la causa respeta el límite de 200 del contrato', () async {
      // 200 se acepta; 201 se rechaza junto al campo aunque la UI ya recorte.
      final p = await registrar(maquinaId: 7, causa: 'x' * maxCausaDeParo);
      expect(p.causa.length, maxCausaDeParo);
      await expectLater(
        registrar(maquinaId: 7, causa: 'x' * (maxCausaDeParo + 1)),
        throwsA(isA<ErrorDeValidacion>().having((e) => e.campo, 'campo', 'causa')),
      );
      expect(await repo.contarPorEnviar(), 1, reason: 'el paro inválido no se guarda');
    });

    test('cerrar un paro local pone el fin y lo deja pendiente de nuevo; uno ya sincronizado se cierra con conexión', () async {
      final p = await registrar(maquinaId: 7, causa: 'x');
      final cerrar = CerrarParoLocal(repo, ahora: () => t0.add(const Duration(hours: 1)));
      final c = await cerrar(p.uuid);
      expect((c.abierto, c.estado), (false, EstadoDeEnvio.pendiente));
      await repo.actualizar(c.copyWith(estado: EstadoDeEnvio.sincronizado));
      await expectLater(cerrar(p.uuid), throwsA(isA<ErrorDeValidacion>()));
    });
  });

  group('Sincronizar al reconectar (RF-13, Matriz §3.3)', () {
    test('envía en orden con progreso «n de m» y los deja Sincronizados', () async {
      for (var i = 0; i < 3; i++) { await registrar(maquinaId: 7, causa: 'c$i'); }
      final progreso = <String>[];
      final r = await Sincronizador(repo, EnviadorFalso()).sincronizar(alAvanzar: (p) => progreso.add('${p.actual} de ${p.total}'));
      expect(progreso, ['1 de 3', '2 de 3', '3 de 3']);
      expect((r.enviados, r.conError, r.sinTerminar), (3, 0, 0));
      expect(repo.datos.values.every((p) => p.estado == EstadoDeEnvio.sincronizado), isTrue);
    });

    test('lo ya sincronizado NO se reenvía, y un reintento usa el mismo UUID (sin duplicados)', () async {
      await registrar(maquinaId: 7, causa: 'a');
      final env = EnviadorFalso();
      final s = Sincronizador(repo, env);
      await s.sincronizar();
      await s.sincronizar();
      expect(env.vistos, ['uuid-1'], reason: 'una vez sincronizado ya no viaja');
    });

    test('«duplicado» cuenta como llegado, pero «a revisión» NO: el servidor no guardó el paro', () async {
      final a = await registrar(maquinaId: 7, causa: 'a');
      final b = await registrar(maquinaId: 7, causa: 'b');
      final env = EnviadorFalso()..respuestaFija = {a.uuid: ResultadoDelServidor.duplicado, b.uuid: ResultadoDelServidor.aRevision};
      final resumen = await Sincronizador(repo, env).sincronizar();
      expect(repo.datos[a.uuid]!.estado, EstadoDeEnvio.sincronizado);
      expect(repo.datos[b.uuid]!.estado, EstadoDeEnvio.errorDeEnvio);
      expect(repo.datos[b.uuid]!.ultimoError, contains('revisión'));
      expect((resumen.enviados, resumen.conError), (1, 1));
    });

    test('un paro con error queda «Error de envío», no frena a los demás, y Reintentar lo envía', () async {
      final a = await registrar(maquinaId: 7, causa: 'a');
      final b = await registrar(maquinaId: 7, causa: 'b');
      final env = EnviadorFalso()..fallanEstos = {a.uuid};
      final r = await Sincronizador(repo, env).sincronizar();
      expect((r.enviados, r.conError), (1, 1));
      expect(repo.datos[a.uuid]!.estado, EstadoDeEnvio.errorDeEnvio);
      expect(repo.datos[a.uuid]!.ultimoError, 'No se pudo enviar. Toca Reintentar.');
      expect(repo.datos[b.uuid]!.estado, EstadoDeEnvio.sincronizado);

      env.fallanEstos = {};
      await Sincronizador(repo, env).sincronizar();
      expect(repo.datos[a.uuid]!.estado, EstadoDeEnvio.sincronizado);
      expect(repo.datos[a.uuid]!.ultimoError, isNull);
    });

    test('sin conexión: se detiene y los paros siguen PENDIENTES (no en error)', () async {
      for (var i = 0; i < 3; i++) { await registrar(maquinaId: 7, causa: 'c$i'); }
      final env = EnviadorFalso()..falla = SinConexion();
      final r = await Sincronizador(repo, env).sincronizar();
      expect((r.enviados, r.conError, r.sinTerminar), (0, 0, 3));
      expect(repo.datos.values.every((p) => p.estado == EstadoDeEnvio.pendiente), isTrue);
    });

    test('sesión vencida: se detiene sin marcar error, para reautenticar y seguir', () async {
      await registrar(maquinaId: 7, causa: 'a');
      final r = await Sincronizador(repo, EnviadorFalso()..falla = SesionVencida()).sincronizar();
      expect(r.sinTerminar, 1);
      expect(repo.datos.values.single.estado, EstadoDeEnvio.pendiente);
    });

    test('dos sincronizaciones a la vez no duplican el envío', () async {
      await registrar(maquinaId: 7, causa: 'a');
      final env = EnviadorFalso();
      final s = Sincronizador(repo, env);
      await Future.wait([s.sincronizar(), s.sincronizar()]);
      expect(env.vistos, ['uuid-1']);
    });

    test('el cuerpo enviado lleva UUID, captured_at en UTC y NO lleva PYME (la fija el servidor)', () async {
      final p = await registrar(maquinaId: 7, causa: 'a');
      final j = p.aJson();
      expect(j['uuid_cliente'], 'uuid-1');
      expect(j['captured_at'], '2026-10-25T14:30:00.000Z');
      expect(j.keys, isNot(contains('pyme_id')));
    });

    test('inicio, fin y captured_at viajan en UTC con Z aunque el reloj del teléfono sea local', () {
      // El servidor compara marcas de tiempo absolutas: una fecha local sin zona
      // se interpretaría como otra hora (o se rechazaría por reloj desfasado).
      final local = DateTime(2026, 10, 25, 8, 30);
      final fin = local.add(const Duration(minutes: 5));
      final p = ParoLocal(
        uuid: 'u-1', maquinaId: 7, tipo: TipoDeParo.noPlanificado, causa: 'x',
        inicio: local, fin: fin, capturedAt: local,
      );
      final j = p.aJson();
      expect(j['inicio'], local.toUtc().toIso8601String());
      expect(j['fin'], fin.toUtc().toIso8601String());
      expect(j['captured_at'], local.toUtc().toIso8601String());
      expect([j['inicio'], j['fin'], j['captured_at']].every((v) => (v as String).endsWith('Z')), isTrue);
    });
  });
}
