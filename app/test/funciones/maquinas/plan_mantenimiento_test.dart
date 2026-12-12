// S4 · Plan de mantenimiento: si la máquina no tiene fecha de compra, la pantalla
// explica dónde se registra y ofrece ir a la máquina en vez de dejar un callejón.
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class RepoPlan extends RepositorioVacio {
  RepoPlan({this.plan});
  final PlanDeMantenimientoItem? plan;

  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];

  @override
  Future<PlanDeMantenimientoItem> planDeMantenimiento(int maquinaId) async =>
      plan ??
      PlanDeMantenimientoItem(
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

  testWidgets('Modo Básico: el Plan explica el mantenimiento por fecha y no inventa riesgo', (t) async {
    final plan = PlanDeMantenimientoItem(
      maquinaId: 7,
      maquina: 'Torno CNC 03',
      fechaCompra: '2026-01-01',
      nivelDeRiesgo: 'bajo',
      estadoGeneral: 'al_dia',
      modo: 'basico',
      tareas: const [
        TareaDePlanItem(
          tarea: 'Revisión general', cadaCuanto: '180 días', estado: 'al_dia',
          fechaSugerida: '2026-06-30', fuente: 'Intervalo por defecto (sin Manual aprobado)',
          origen: 'intervalo_por_defecto',
        ),
      ],
    );
    await montar(t, Rol.r01, repositorio: RepoPlan(plan: plan));
    GoRouterAyuda.de(t).go('/plan-mantenimiento/7');
    await t.pumpAndSettle();

    expect(
      find.text('Modo Básico: Mantenimiento por fecha de compra. Conecta sensores para activar la IA predictiva.'),
      findsOneWidget,
    );
    expect(find.text('Revisión general'), findsOneWidget);
    expect(find.textContaining('Nivel de riesgo:'), findsNothing);
  });
}
