import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

/// DT-135: el Administrador desactiva y reactiva cuentas desde el panel.
class _RepoConCuentas extends RepositorioVacio {
  final cambios = <(int, bool)>[];
  var activa = true;

  @override
  Future<List<CuentaDePlataforma>> cuentasDeLaPlataforma() async => [
        const CuentaDePlataforma(id: 1, correo: 'yo@fab.mx', rol: 'R-05', pyme: null, activa: true, propia: true),
        CuentaDePlataforma(id: 2, correo: 'ana@taller.mx', rol: 'R-04', pyme: 'Taller Norte', activa: activa, propia: false),
      ];

  @override
  Future<void> cambiarEstadoDeCuenta(int id, {required bool activa}) async {
    cambios.add((id, activa));
    this.activa = activa;
  }
}

Future<void> _abrirCuentas(WidgetTester t, _RepoConCuentas repo) async {
  await montar(t, Rol.r05, repositorio: repo);
  await t.tap(find.text('Usuarios'));
  await t.pumpAndSettle();
}

void main() {
  testWidgets('desactivar pide confirmación y la lista refleja el cambio', (t) async {
    final repo = _RepoConCuentas();
    await _abrirCuentas(t, repo);
    expect(find.byTooltip('Desactivar cuenta'), findsOneWidget, reason: 'la cuenta propia no se puede desactivar');

    await t.tap(find.byTooltip('Desactivar cuenta'));
    await t.pumpAndSettle();
    expect(repo.cambios, isEmpty);
    await t.tap(find.text('Desactivar'));
    await t.pumpAndSettle();

    expect(repo.cambios, [(2, false)]);
    expect(find.byTooltip('Reactivar cuenta'), findsOneWidget);
    expect(find.textContaining('Desactivada'), findsOneWidget);
  });
}
