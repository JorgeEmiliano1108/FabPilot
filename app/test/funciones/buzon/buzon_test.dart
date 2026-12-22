// RF-35: Buzón de recomendaciones. El Administrador y el Técnico escriben; el administrador de la aplicación (R-05) lee.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

class _RepoBuzon extends RepositorioVacio {
  final enviados = <String>[];
  Object? fallo;
  int total = 1;

  @override
  Future<void> enviarRecomendacion(String texto) async {
    final f = fallo;
    if (f != null) throw f;
    enviados.add(texto);
  }

  @override
  Future<PaginaDeRecomendaciones> recomendaciones({int pagina = 1}) async => PaginaDeRecomendaciones(total: total, items: [
        RecomendacionItem(id: pagina, texto: 'Idea de la página $pagina', pyme: 'Metalmecánica del Bajío',
            rol: 'R-04', creado: DateTime.utc(2026, 12, 22, 10)),
      ]);
}

Future<void> abrirBuzon(WidgetTester t) async {
  await t.tap(find.byTooltip('Abrir menú'));
  await t.pumpAndSettle();
  await t.tap(find.text('Buzón de recomendaciones'));
  await t.pumpAndSettle();
}

void main() {
  for (final rol in [Rol.r01, Rol.r04]) {
    testWidgets('${rol.codigo} abre el Buzón desde el menú, envía y el campo queda limpio', (t) async {
      final repo = _RepoBuzon();
      await montar(t, rol, repositorio: repo);
      await abrirBuzon(t);
      await t.enterText(find.byType(TextField), '  Quisiera exportar a Excel.  ');
      await t.tap(find.text('Enviar'));
      await t.pumpAndSettle();

      expect(repo.enviados, ['Quisiera exportar a Excel.']);
      expect(find.text('Gracias. Tu recomendación llegó.'), findsOneWidget);
      expect(t.widget<TextField>(find.byType(TextField)).controller!.text, isEmpty);
    });
  }

  testWidgets('antes de escribir se dice quién lo leerá', (t) async {
    await montar(t, Rol.r04, repositorio: _RepoBuzon());
    await abrirBuzon(t);
    expect(find.textContaining('administrador de la aplicación'), findsOneWidget);
    expect(find.textContaining('el nombre de tu empresa y tu rol'), findsOneWidget);
  });

  testWidgets('un mensaje vacío no se envía', (t) async {
    final repo = _RepoBuzon();
    await montar(t, Rol.r04, repositorio: repo);
    await abrirBuzon(t);
    await t.enterText(find.byType(TextField), '   ');
    await t.tap(find.text('Enviar'));
    await t.pumpAndSettle();
    expect(repo.enviados, isEmpty);
    expect(find.text('Escribe tu recomendación antes de enviarla.'), findsOneWidget);
  });

  testWidgets('si no se pudo enviar, el texto no se pierde', (t) async {
    final repo = _RepoBuzon()..fallo = const SinConexion();
    await montar(t, Rol.r04, repositorio: repo);
    await abrirBuzon(t);
    await t.enterText(find.byType(TextField), 'Una idea larga');
    await t.tap(find.text('Enviar'));
    await t.pumpAndSettle();
    expect(find.textContaining('Tu texto sigue aquí'), findsOneWidget);
    expect(t.widget<TextField>(find.byType(TextField)).controller!.text, 'Una idea larga');
  });

  testWidgets('R-05 lee el Buzón en su panel, con empresa y rol, y carga más', (t) async {
    final repo = _RepoBuzon()..total = 2;
    await montar(t, Rol.r05, repositorio: repo);
    await t.tap(find.widgetWithText(ChoiceChip, 'Buzón'));
    await t.pumpAndSettle();
    expect(find.text('Idea de la página 1'), findsOneWidget);
    expect(find.textContaining('Metalmecánica del Bajío · Técnico'), findsOneWidget);

    await t.tap(find.text('Cargar más'));
    await t.pumpAndSettle();
    expect(find.text('Idea de la página 2'), findsOneWidget);
  });

  testWidgets('R-05 no entra al formulario de envío', (t) async {
    await montar(t, Rol.r05);
    GoRouterAyuda.de(t).go('/buzon');
    await t.pumpAndSettle();
    expect(GoRouterAyuda.de(t).state.uri.path, '/panel');
  });
}
