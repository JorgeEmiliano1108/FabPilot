// Bitácora por rol desde la interfaz (S3–S4 del plan de pruebas por rol).
// R-04 solo ve y escribe en la bitácora de la Máquina que elige; R-01 lee la de toda
// su PYME, filtra por tipo y también necesita Máquina para escribir. La pantalla no
// inventa filas ni llama al servidor cuando el rol no puede leer.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../../ayudas.dart';

EntradaBitacoraItem entrada(int id, {int? maquina, String tipo = 'nota_tecnica', String accion = ''}) =>
    EntradaBitacoraItem(
      id: id,
      maquinaId: maquina,
      maquinaNombre: maquina == 7 ? 'Torno CNC 03' : 'Fresadora CNC 02',
      tipo: tipo,
      accion: accion.isEmpty ? 'Acción $id' : accion,
      actorNombre: 'Marco Díaz',
      creado: DateTime.utc(2026, 12, 11, 9, id),
    );

class RepoBitacora extends RepositorioVacio {
  final llamadas = <({int? maquinaId, String? tipo})>[];
  final escritas = <({int maquina, String accion})>[];
  final porMaquina = <int, List<EntradaBitacoraItem>>{
    7: [entrada(1, maquina: 7, accion: 'Ruido en husillo')],
    9: [entrada(2, maquina: 9, accion: 'Fuga de aceite')],
  };
  Object? errorAlLeer;

  @override
  Future<List<MaquinaPanel>> panel() async => [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'medio', puntaje: 0.5),
        MaquinaPanel(id: 9, nombre: 'Fresadora CNC 02', marca: 'Haas', modelo: 'TM-1', umbral: 0.7, nivelDeRiesgo: 'bajo', puntaje: 0.3),
      ];

  @override
  Future<List<EntradaBitacoraItem>> bitacora({int? maquinaId, String? tipo}) async {
    llamadas.add((maquinaId: maquinaId, tipo: tipo));
    final error = errorAlLeer;
    if (error != null) throw error;
    final filas = maquinaId == null ? porMaquina.values.expand((f) => f) : (porMaquina[maquinaId] ?? const []);
    return filas.where((e) => tipo == null || e.tipo == tipo).toList();
  }

  @override
  Future<void> escribirBitacora({required int maquina, required String accion}) async {
    escritas.add((maquina: maquina, accion: accion));
    porMaquina[maquina] = [...?porMaquina[maquina], entrada(99, maquina: maquina, accion: accion)];
  }
}

Future<void> abrirBitacora(WidgetTester t) async {
  // La navegación hasta la pantalla ya la prueba S2; aquí se empieza en ella.
  GoRouterAyuda.de(t).go('/bitacora');
  await t.pumpAndSettle();
}

Future<void> elegirMaquina(WidgetTester t, String nombre) async {
  await t.tap(find.byType(SelectorDeMaquina));
  await t.pumpAndSettle();
  await t.tap(find.text(nombre).last);
  await t.pumpAndSettle();
}

void main() {
  testWidgets('R-04 sin Máquina: no pide la bitácora y pide elegir una', (t) async {
    final repo = RepoBitacora();
    await montar(t, Rol.r04, repositorio: repo);
    await abrirBitacora(t);

    expect(repo.llamadas, isEmpty);
    expect(find.text('Elige una máquina para ver y escribir su bitácora.'), findsOneWidget);
  });

  testWidgets('R-04 con Máquina: solo pide y muestra la de esa Máquina', (t) async {
    final repo = RepoBitacora();
    await montar(t, Rol.r04, repositorio: repo);
    await abrirBitacora(t);
    await elegirMaquina(t, 'Torno CNC 03');

    expect(repo.llamadas, [(maquinaId: 7, tipo: null)]);
    expect(find.text('Ruido en husillo'), findsOneWidget);
    expect(find.text('Fuga de aceite'), findsNothing, reason: 'la bitácora de otra Máquina no se muestra');
  });

  testWidgets('R-04 escribe una Nota técnica y la ve aparecer', (t) async {
    final repo = RepoBitacora();
    await montar(t, Rol.r04, repositorio: repo);
    await abrirBitacora(t);
    await elegirMaquina(t, 'Torno CNC 03');

    await t.enterText(find.byType(TextField).last, 'Cambiar rodamiento');
    await t.pump();
    await t.tap(find.text('Escribir en bitácora'));
    await t.pumpAndSettle();

    expect(repo.escritas, [(maquina: 7, accion: 'Cambiar rodamiento')]);
    expect(find.text('Cambiar rodamiento'), findsOneWidget);
  });

  testWidgets('R-04 con una Máquina ajena ve el error y no inventa filas', (t) async {
    final repo = RepoBitacora()..errorAlLeer = ErrorDelServidor(404, 'Esa máquina no existe en tu PYME.');
    await montar(t, Rol.r04, repositorio: repo);
    await abrirBitacora(t);
    await elegirMaquina(t, 'Torno CNC 03');

    expect(find.text('Esa máquina no existe en tu PYME.'), findsOneWidget);
    expect(find.text('Ruido en husillo'), findsNothing);
  });

  testWidgets('R-01 lee toda su PYME al abrir', (t) async {
    final repo = RepoBitacora();
    await montar(t, Rol.r01, repositorio: repo);
    await abrirBitacora(t);

    expect(repo.llamadas.first, (maquinaId: null, tipo: null));
    expect(find.text('Ruido en husillo'), findsOneWidget);
    expect(find.text('Fuga de aceite'), findsOneWidget);
  });

  testWidgets('R-01 filtra por tipo y el filtro lo resuelve el servidor', (t) async {
    final repo = RepoBitacora();
    await montar(t, Rol.r01, repositorio: repo);
    await abrirBitacora(t);

    await t.tap(find.widgetWithText(ChoiceChip, 'Nota técnica'));
    await t.pumpAndSettle();

    expect(repo.llamadas.last, (maquinaId: null, tipo: 'nota_tecnica'));
  });

  testWidgets('R-01 no escribe sin Máquina aunque haya texto', (t) async {
    final repo = RepoBitacora();
    await montar(t, Rol.r01, repositorio: repo);
    await abrirBitacora(t);

    await t.enterText(find.byType(TextField).last, 'Revisar guardas');
    await t.pump();
    await t.tap(find.text('Escribir en bitácora'));
    await t.pumpAndSettle();
    expect(repo.escritas, isEmpty, reason: 'sin Máquina el botón está deshabilitado');

    await elegirMaquina(t, 'Fresadora CNC 02');
    await t.tap(find.text('Escribir en bitácora'));
    await t.pumpAndSettle();
    expect(repo.escritas, [(maquina: 9, accion: 'Revisar guardas')]);
  });
}
