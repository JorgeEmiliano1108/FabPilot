// S4 · Plan de mantenimiento: si la máquina no tiene fecha de compra, la pantalla
// explica dónde se registra y ofrece ir a la máquina en vez de dejar un callejón.
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class RepoPlan extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];

  @override
  Future<PlanDeMantenimientoItem> planDeMantenimiento(int maquinaId) async => PlanDeMantenimientoItem(
        maquinaId: maquinaId,
        maquina: 'Torno CNC 03',
        fechaCompra: null,
        nivelDeRiesgo: 'bajo',
        estadoGeneral: 'al_dia',
        tareas: const [],
      );
}

void main() {
  testWidgets('sin fecha de compra: lo explica y «Ver máquina» lleva al Hub', (t) async {
    await montar(t, Rol.r01, repositorio: RepoPlan());
    GoRouterAyuda.de(t).go('/plan-mantenimiento/7');
    await t.pumpAndSettle();

    expect(find.text('Sin fecha de compra'), findsNothing);
    expect(find.text('La fecha de compra se registra al dar de alta la máquina.'), findsOneWidget);
    await t.tap(find.text('Ver máquina'));
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).routerDelegate.currentConfiguration.uri.path, '/maquinas/7');
  });
}
