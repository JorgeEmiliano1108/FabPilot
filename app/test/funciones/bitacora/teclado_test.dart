// RF-20 · Teclado: en pantalla pequeña el compositor de la Bitácora no debe desbordar
// ni quedar debajo del teclado, tampoco para R-01 con su fila de filtros.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';

import '../../ayudas.dart';

class RepoBitacora extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];
}

void main() {
  for (final rol in [Rol.r04, Rol.r01]) {
    for (final tam in [const Size(360, 640), const Size(412, 915)]) {
      testWidgets('$rol $tam: con el teclado abierto, la Bitácora no desborda y el botón queda a la vista', (t) async {
        await montar(t, rol, repositorio: RepoBitacora(), tam: tam);
        GoRouterAyuda.de(t).go('/bitacora');
        await t.pumpAndSettle();
        await t.tap(find.byType(TextField).first);
        await t.pump();
        t.view.viewInsets = const FakeViewPadding(bottom: 300);
        await t.pumpAndSettle();

        expect(t.takeException(), isNull, reason: 'la Bitácora no debe desbordar con el teclado');
        await t.ensureVisible(find.widgetWithText(BotonPrincipal, 'Escribir en bitácora'));
        await t.pumpAndSettle();
        final boton = t.getRect(find.widgetWithText(BotonPrincipal, 'Escribir en bitácora'));
        expect(boton.bottom, lessThanOrEqualTo(tam.height - 300 + 0.5),
            reason: 'el teclado tapa «Escribir en bitácora»');
      });
    }
  }
}
