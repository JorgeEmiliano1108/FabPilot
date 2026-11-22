import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';

void main() {
  testWidgets('P2: muestra la máquina con su nivel y abre P4 al tocar la tarjeta', (t) async {
    await montar(t, Rol.r01);
    expect(find.text('Torno CNC 03'), findsOneWidget);
    expect(find.text('Alto'), findsWidgets);
    await t.tap(find.text('Torno CNC 03'));
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/alerta/1');
  });

  testWidgets('P3: lista los paros con su causa y duración', (t) async {
    await montar(t, Rol.r04);
    expect(find.text('Paros'), findsWidgets);
    expect(find.text('Desgaste del rodamiento del husillo'), findsOneWidget);
    expect(find.textContaining('3 h'), findsOneWidget);
  });

  testWidgets('P4: muestra diagnóstico, evidencia y repuesto sin botones de aprobación', (t) async {
    await montar(t, Rol.r01);
    GoRouterAyuda.de(t).go('/alerta/1');
    await t.pumpAndSettle();
    expect(find.text('Desgaste del rodamiento del husillo'), findsOneWidget);
    expect(find.text('Lectura L-20481'), findsOneWidget);
    expect(find.text('Ver borrador de orden'), findsOneWidget);
    expect(find.text('Aprobar'), findsNothing);
  });

  testWidgets('P5: abre el detalle y aprueba solo tras confirmar', (t) async {
    final api = ApiDemoFalsa();
    await montar(t, Rol.r01, api: api);
    GoRouterAyuda.de(t).go('/borradores');
    await t.pumpAndSettle();
    expect(find.text('Rodamiento 6205-2RS'), findsWidgets);
    await t.tap(find.text('Rodamiento 6205-2RS').first);
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/borradores/1');
    await t.tap(find.text('Aprobar'));
    await t.pumpAndSettle();
    expect(find.text('Esta acción quedará registrada con tu nombre.'), findsOneWidget);
    expect(api.decisiones, 0);                     // abrir el diálogo no decide nada
    await t.tap(find.text('Confirmar'));
    await t.pumpAndSettle();
    expect(api.decisiones, 1);
    expect(api.ultimaAprobar, isTrue);
  });

  testWidgets('P6: muestra la métrica primaria y las tarjetas de indicadores', (t) async {
    await montar(t, Rol.r01);
    GoRouterAyuda.de(t).go('/tablero');
    await t.pumpAndSettle();
    expect(find.text('Horas de paro no planificado'), findsWidgets);
    expect(find.text('7.0'), findsWidgets);        // tarjeta y barra de tendencia
    expect(find.text('MTBF'), findsOneWidget);
  });
}
