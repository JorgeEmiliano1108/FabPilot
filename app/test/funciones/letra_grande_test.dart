// DT-134, visto en el teléfono (387 dp, letra al 200 %): la barra inferior partía «Máquinas» y
// «Borradores», y el compositor fijo de la Bitácora dejaba ver una línea del historial.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';

import '../ayudas.dart';

const _telefono = Size(387, 860);

class _Repo extends RepositorioVacio {
  final escrituras = <(int, String)>[];

  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];

  @override
  Future<void> escribirBitacora({required int maquina, required String accion}) async => escrituras.add((maquina, accion));
}

Future<_Repo> _bitacora(WidgetTester t, double escala) async {
  final repo = _Repo();
  await montar(t, Rol.r04, repositorio: repo, tam: _telefono, escala: escala);
  GoRouterAyuda.de(t).go('/bitacora');
  await t.pumpAndSettle();
  return repo;
}

void main() {
  testWidgets('a 200 % ninguna etiqueta de la barra inferior se parte', (t) async {
    await montar(t, Rol.r04, tam: _telefono, escala: 2);

    for (final etiqueta in ['Hoy', 'Máquinas', 'Paros', 'Borradores', 'Bitácora']) {
      final texto = find.descendant(of: find.byType(NavigationBar), matching: find.text(etiqueta));
      expect(t.getSize(texto).height, lessThan(30), reason: '«$etiqueta» cabe en una línea');
    }
  });

  testWidgets('con letra normal la Bitácora conserva el formulario fijo', (t) async {
    await _bitacora(t, 1);

    expect(find.widgetWithText(CampoDeTexto, 'Acción'), findsOneWidget);
  });

  testWidgets('a 200 % la Bitácora escribe desde una hoja y deja sitio al historial', (t) async {
    final repo = await _bitacora(t, 2);
    expect(find.byType(CampoDeTexto), findsNothing, reason: 'el formulario no ocupa la pantalla');

    await t.tap(find.text('Elige una máquina'));
    await t.pumpAndSettle();
    await t.tap(find.text('Torno CNC 03').last);
    await t.pumpAndSettle();
    await t.tap(find.widgetWithText(BotonPrincipal, 'Escribir en bitácora'));
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).last, 'Cambié la banda');
    await t.pumpAndSettle();
    await t.ensureVisible(find.widgetWithText(BotonPrincipal, 'Escribir en bitácora').last);
    await t.tap(find.widgetWithText(BotonPrincipal, 'Escribir en bitácora').last);
    await t.pumpAndSettle();

    expect(repo.escrituras, [(7, 'Cambié la banda')]);
    expect(find.byType(CampoDeTexto), findsNothing, reason: 'la hoja se cierra al guardar');
    expect(find.text('Guardado.'), findsOneWidget);
    expect(t.takeException(), isNull);
  });
}
