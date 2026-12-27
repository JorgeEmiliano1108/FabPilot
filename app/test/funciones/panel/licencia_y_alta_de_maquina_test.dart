import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class _Repo extends RepositorioVacio {
  final licencias = <(int, int, String?)>[];
  final maquinas = <(int, String)>[];

  @override
  Future<List<PymeItem>> pymes() async =>
      const [PymeItem(id: 7, nombre: 'Taller Norte', maquinas: 3, limiteMaquinas: 5)];

  @override
  Future<void> cambiarLicencia(int pyme, {required int limiteMaquinas, String? vence}) async =>
      licencias.add((pyme, limiteMaquinas, vence));

  @override
  Future<int> crearMaquinaPlataforma(
      {required int pyme, required String nombre, required String umbral, required String fechaCompra}) async {
    maquinas.add((pyme, fechaCompra));
    return 1;
  }
}

Finder _campo(String etiqueta) => find.widgetWithText(TextField, etiqueta);

Future<void> _abrir(WidgetTester t, _Repo repo, String alta) async {
  await montar(t, Rol.r05, repositorio: repo);
  await t.tap(find.text('Altas'));
  await t.pumpAndSettle();
  await t.tap(find.text('Nueva PYME'));
  await t.pumpAndSettle();
  await t.tap(find.text(alta).last);
  await t.pumpAndSettle();
}

Future<void> _tocar(WidgetTester t, Finder que) async {
  await t.ensureVisible(que);
  await t.tap(que);
  await t.pumpAndSettle();
}

Future<void> _elegirEmpresa(WidgetTester t) async {
  await _tocar(t, find.text('Elige una empresa'));
  await t.tap(find.text('Taller Norte').last);
  await t.pumpAndSettle();
}

void main() {
  testWidgets('el Administrador ve el uso de la licencia y la amplía con vencimiento', (t) async {
    final repo = _Repo();
    await _abrir(t, repo, 'Licencia de una PYME');
    await _elegirEmpresa(t);

    expect(find.text('Usa 3 de 5 máquinas.'), findsOneWidget);
    expect(t.widget<TextField>(_campo('Límite de máquinas')).controller!.text, '5');

    await t.enterText(_campo('Límite de máquinas'), '8');
    await t.enterText(_campo('Vence (opcional)'), '2099-01-31');
    await _tocar(t, find.text('Guardar'));

    expect(repo.licencias, [(7, 8, '2099-01-31')]);
  });

  testWidgets('una fecha o un límite mal escritos no se envían', (t) async {
    final repo = _Repo();
    await _abrir(t, repo, 'Licencia de una PYME');
    await _elegirEmpresa(t);

    await t.enterText(_campo('Vence (opcional)'), '31/01/2099');
    await _tocar(t, find.text('Guardar'));
    expect(find.text('Escribe la fecha como AAAA-MM-DD.'), findsOneWidget);

    await t.enterText(_campo('Vence (opcional)'), '');
    await t.enterText(_campo('Límite de máquinas'), 'muchas');
    await _tocar(t, find.text('Guardar'));
    expect(find.text('Escribe un número entero de 0 a 10000.'), findsOneWidget);
    expect(repo.licencias, isEmpty);
  });

  testWidgets('el alta de máquina del Administrador pide la fecha de compra', (t) async {
    final repo = _Repo();
    await _abrir(t, repo, 'Nueva máquina');
    await t.enterText(_campo('Nombre'), 'Prensa 9');
    await t.enterText(_campo('Umbral'), '0.70');
    await _elegirEmpresa(t);

    await _tocar(t, find.text('Guardar'));
    expect(find.text('Escribe la fecha como AAAA-MM-DD.'), findsOneWidget);
    expect(repo.maquinas, isEmpty);

    await t.enterText(_campo('Fecha de compra'), '2026-01-15');
    await _tocar(t, find.text('Guardar'));
    expect(repo.maquinas, [(7, '2026-01-15')]);
  });
}
