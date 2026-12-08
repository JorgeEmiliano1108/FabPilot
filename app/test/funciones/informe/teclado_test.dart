// RF-22 · Teclado: en pantalla pequeña, el teclado no debe desbordar la pantalla del
// Informe ni dejar «Guardar nota» fuera de alcance.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';

import '../../ayudas.dart';

class RepoInforme extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];
  @override
  Future<String> informe(int maquinaId) async => '# Informe técnico';
}

Future<void> montarInforme(WidgetTester t, Size tam) async {
  await montar(t, Rol.r04, repositorio: RepoInforme(), tam: tam);
  GoRouterAyuda.de(t).go('/informe');
  await t.pumpAndSettle();
  await t.tap(find.text('Elige una máquina'));
  await t.pumpAndSettle();
  await t.tap(find.text('Torno CNC 03').last);
  await t.pumpAndSettle();
}

void main() {
  for (final tam in [const Size(360, 640), const Size(412, 915)]) {
    testWidgets('$tam: con el teclado abierto, «Guardar nota» queda a la vista y sin desbordar', (t) async {
      await montarInforme(t, tam);
      await t.tap(find.byType(TextField).first);
      await t.pump();
      t.view.viewInsets = const FakeViewPadding(bottom: 300);
      await t.pumpAndSettle();

      expect(t.takeException(), isNull, reason: 'la pantalla no debe desbordar con el teclado');
      await t.ensureVisible(find.widgetWithText(BotonPrincipal, 'Guardar nota'));
      await t.pumpAndSettle();
      final boton = t.getRect(find.widgetWithText(BotonPrincipal, 'Guardar nota'));
      expect(boton.bottom, lessThanOrEqualTo(tam.height - 300 + 0.5),
          reason: 'el teclado tapa «Guardar nota»');
    });
  }
}
