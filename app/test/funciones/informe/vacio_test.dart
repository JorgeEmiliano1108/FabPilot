// RF-22 · Estado vacío del Informe: el botón de guardar deshabilitado tiene que decir
// por qué, no solo quedarse apagado.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class RepoInforme extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];
  @override
  Future<String> informe(int maquinaId) async => '# Informe técnico';
}

Finder _nota() => find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Nota técnica');

void main() {
  testWidgets('sin máquina elegida, el campo de nota explica que hace falta una', (t) async {
    await montar(t, Rol.r04, repositorio: RepoInforme());
    GoRouterAyuda.de(t).go('/informe');
    await t.pumpAndSettle();

    expect(t.widget<TextField>(_nota()).decoration?.helperText, 'Elige una máquina para guardar la nota.');
    await t.tap(find.text('Elige una máquina'));
    await t.pumpAndSettle();
    await t.tap(find.text('Torno CNC 03').last);
    await t.pumpAndSettle();
    expect(t.widget<TextField>(_nota()).decoration?.helperText, 'Máximo 500 caracteres');
  });
}
