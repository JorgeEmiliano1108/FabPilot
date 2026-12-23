// Logs del sistema desde el panel del Vigilante (S5 del plan de pruebas por rol).
// R-05 es el único rol que ve los logs técnicos; consulta, filtra y abre el detalle.
// El enmascarado lo hace C-03 antes de responder, así que aquí se comprueba que la
// pantalla muestra lo que el servidor manda y no añade datos de negocio.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/panel/presentacion/pantalla_panel.dart';
import 'package:mantenimiento_predictivo/funciones/paros/presentacion/pantalla_paros.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class RepoPanel extends RepositorioVacio {
  final consultas = <({String? nivel, String texto})>[];
  final logs = [
    LogDeSistema(
      id: 1, nivel: 'aviso', componente: 'nucleo', mensaje: 'Umbral actualizado',
      solicitud: 'req-1', traza: 'traza-1', creado: '2026-12-11T09:30:00Z',
    ),
    LogDeSistema(
      id: 2, nivel: 'error', componente: 'ms-agentes', mensaje: 'Fallo del modelo',
      creado: '2026-12-11T09:31:00Z',
    ),
  ];

  @override
  Future<List<LogDeSistema>> logsDelSistema({String? nivel, String? componente, String? solicitud,
      String? texto, int limite = 50, int offset = 0}) async {
    consultas.add((nivel: nivel, texto: texto ?? ''));
    return logs.where((l) {
      final porNivel = nivel == null || l.nivel == nivel;
      final porTexto = texto == null || texto.isEmpty || l.mensaje.contains(texto) || l.componente.contains(texto);
      return porNivel && porTexto;
    }).toList();
  }
}

Future<void> abrirLogs(WidgetTester t) async {
  await t.tap(find.widgetWithText(ChoiceChip, 'Logs'));
  await t.pumpAndSettle();
}

void main() {
  testWidgets('R-05 abre Logs y consulta sin filtros', (t) async {
    final repo = RepoPanel();
    await montar(t, Rol.r05, repositorio: repo);
    await abrirLogs(t);

    expect(repo.consultas, [(nivel: null, texto: '')]);
    expect(find.text('Umbral actualizado'), findsOneWidget);
    expect(find.text('Fallo del modelo'), findsOneWidget);
    expect(find.text('nucleo'), findsOneWidget);
  });

  testWidgets('R-05 filtra por nivel y por texto', (t) async {
    final repo = RepoPanel();
    await montar(t, Rol.r05, repositorio: repo);
    await abrirLogs(t);

    await t.tap(find.widgetWithText(ChoiceChip, 'Error'));
    await t.pumpAndSettle();
    expect(repo.consultas.last.nivel, 'error');
    expect(find.text('Fallo del modelo'), findsOneWidget);
    expect(find.text('Umbral actualizado'), findsNothing);

    await t.enterText(find.byType(TextField).first, 'modelo');
    await t.tap(find.byTooltip('Buscar en logs').last);
    await t.pumpAndSettle();
    expect(repo.consultas.last, (nivel: 'error', texto: 'modelo'));
  });

  testWidgets('R-05 abre el detalle de un log con sus campos', (t) async {
    final repo = RepoPanel();
    await montar(t, Rol.r05, repositorio: repo);
    await abrirLogs(t);

    await t.tap(find.text('Umbral actualizado'));
    await t.pumpAndSettle();

    final dialogo = find.byType(AlertDialog);
    expect(dialogo, findsOneWidget);
    for (final valor in ['Aviso', 'nucleo', 'Umbral actualizado', 'req-1', 'traza-1']) {
      expect(find.descendant(of: dialogo, matching: find.text(valor)), findsOneWidget, reason: valor);
    }
  });

  testWidgets('el panel no ofrece datos de negocio de las PYMES', (t) async {
    await montar(t, Rol.r05, repositorio: RepoPanel());
    await abrirLogs(t);

    for (final etiqueta in ['Paros', 'Borradores', 'Máquinas']) {
      expect(find.text(etiqueta), findsNothing, reason: '$etiqueta no es del panel');
    }
  });

  testWidgets('R-04 no puede montar el panel forzando la ruta', (t) async {
    await montar(t, Rol.r04, repositorio: RepoPanel());

    GoRouterAyuda.de(t).go('/panel');
    await t.pumpAndSettle();

    expect(find.byType(PantallaPanel), findsNothing);
    expect(find.byType(PantallaParos), findsOneWidget, reason: 'vuelve a su pantalla inicial');
  });
}
