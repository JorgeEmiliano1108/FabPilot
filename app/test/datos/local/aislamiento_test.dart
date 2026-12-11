// Aislamiento de la cola local entre cuentas (corte 1 del plan de pruebas).
// El teléfono puede pasar de un técnico a otro: un paro pendiente de A no puede
// verlo, cerrarlo ni reenviarlo B, aunque compartan el mismo archivo cifrado.
import 'package:drift/drift.dart' show Value;
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/datos/local/esquema_drift.dart';
import 'package:mantenimiento_predictivo/datos/local/repositorio_drift.dart';
import 'package:mantenimiento_predictivo/datos/local/repositorio_por_propietario.dart';
import 'package:mantenimiento_predictivo/funciones/paros/dominio/paro_local.dart';

ParoLocal paro(String uuid, {String propietario = ''}) => ParoLocal(
      uuid: uuid,
      maquinaId: 7,
      tipo: TipoDeParo.noPlanificado,
      causa: 'Atasco de viruta',
      inicio: DateTime.utc(2026, 12, 10, 9),
      capturedAt: DateTime.utc(2026, 12, 10, 9, 1),
      propietario: propietario,
    );

void main() {
  late BaseLocal bd;
  late RepositorioDriftDeParos base;
  late RepositorioPorPropietario ana, beto;

  setUp(() {
    bd = BaseLocal(NativeDatabase.memory());
    base = RepositorioDriftDeParos(bd);
    ana = RepositorioPorPropietario(base, 'ana@fab.mx');
    beto = RepositorioPorPropietario(base, 'beto@fab.mx');
  });
  tearDown(() => bd.close());

  test('un paro de A no lo ve ni lo envía B', () async {
    await ana.insertar(paro('u-1'));

    expect((await ana.porEnviar()).map((p) => p.uuid), ['u-1']);
    expect(await beto.porEnviar(), isEmpty);
    expect(await beto.contarPorEnviar(), 0);
    expect(await beto.recientes(), isEmpty);
    expect(await beto.obtener('u-1'), isNull);
  });

  test('B no puede actualizar un paro de A', () async {
    await ana.insertar(paro('u-1'));
    final deAna = (await ana.obtener('u-1'))!;

    await expectLater(beto.actualizar(deAna.copyWith(estado: EstadoDeEnvio.errorDeEnvio)), throwsStateError);
    expect((await ana.obtener('u-1'))!.estado, EstadoDeEnvio.pendiente);
  });

  test('el propietario no viaja al servidor', () {
    final cuerpo = paro('u-1', propietario: 'ana@fab.mx').aJson();
    expect(cuerpo.containsKey('propietario'), isFalse);
    expect(cuerpo.values, isNot(contains('ana@fab.mx')));
  });

  test('los paros de la versión anterior se adoptan una vez', () async {
    // Una fila v2 no tiene propietario: se adopta al primer usuario que abre la cola.
    await base.insertar(paro('huerfano'));

    await base.adoptarHuerfanos('ana@fab.mx');
    expect((await ana.porEnviar()).map((p) => p.uuid), ['huerfano']);
    expect(await beto.porEnviar(), isEmpty);
  });

  test('la caché de solo lectura se borra al cerrar sesión, los paros no', () async {
    await ana.insertar(paro('u-1'));
    await bd.into(bd.maquinasCache).insert(MaquinasCacheCompanion.insert(id: const Value(7), nombre: 'Torno CNC 03', umbral: 0.7));

    await ana.limpiarCaches();

    expect(await bd.select(bd.maquinasCache).get(), isEmpty);
    expect((await ana.porEnviar()).map((p) => p.uuid), ['u-1']);
  });
}
