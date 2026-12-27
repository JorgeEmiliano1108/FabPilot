// Slice 2 (RF-10, P6): estados de la pantalla del tablero —carga, error, sin datos y con
// datos— desde la interfaz pública. El repositorio de C-03 se sustituye por uno falso: la
// pantalla no debe inventar ceros ni mostrar códigos cuando el servidor falla.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';

import '../ayudas.dart';

class RepositorioTablero extends RepositorioVacio {
  RepositorioTablero(this._respuesta);
  final Future<TableroIndicadores> Function() _respuesta;
  @override
  Future<TableroIndicadores> tablero() => _respuesta();
}

TableroIndicadores indicadores({
  bool sinDatos = false,
  String mes = 'octubre de 2026',
  double? horasParo = 12.5,
  double? disponibilidad = 92.0,
  double? mtbf = 34.2,
  double? mttr = 1.5,
  double? precision = 88.8,
  double? costoParos = 2400,
  int parosSinCosto = 0,
}) =>
    TableroIndicadores(
      sinDatos: sinDatos,
      mes: mes,
      horasParo: horasParo,
      disponibilidad: disponibilidad,
      mtbf: mtbf,
      mttr: mttr,
      precision: precision,
      costoParos: costoParos,
      parosSinCosto: parosSinCosto,
    );

Future<void> irAlTablero(WidgetTester t) async {
  GoRouterAyuda.de(t).go('/tablero');
  // La ruta transiciona; no se usa pumpAndSettle porque el indicador de carga anima sin fin.
  await t.pump(const Duration(milliseconds: 500));
}

void main() {
  testWidgets('mientras C-03 responde, muestra esqueleto y ningún indicador', (t) async {
    final pendiente = Completer<TableroIndicadores>();
    await montar(t, Rol.r04, repositorio: RepositorioTablero(() => pendiente.future));
    await irAlTablero(t);

    expect(find.byType(BloqueEsqueleto), findsWidgets);
    expect(find.byType(CircularProgressIndicator), findsNothing);
    expect(find.text('Horas de paro no planificado'), findsNothing);
    expect(find.text('Sin datos para este mes'), findsNothing);
  });

  testWidgets('si el servidor falla, lo dice sin códigos ni ceros', (t) async {
    await montar(t, Rol.r04,
        repositorio: RepositorioTablero(() async => throw Exception('HTTP 500')));
    GoRouterAyuda.de(t).go('/tablero');
    await t.pumpAndSettle();

    expect(find.text('No pudimos cargar la información. Inténtalo de nuevo.'), findsOneWidget);
    expect(find.text('Reintentar'), findsOneWidget);
    expect(find.textContaining('500'), findsNothing);
    expect(find.text('Horas de paro no planificado'), findsNothing);
  });

  testWidgets('sin datos en el mes, lo dice y no inventa ceros', (t) async {
    await montar(t, Rol.r04, repositorio: RepositorioTablero(() async => indicadores(sinDatos: true)));
    GoRouterAyuda.de(t).go('/tablero');
    await t.pumpAndSettle();

    expect(find.text('Sin datos para este mes'), findsOneWidget);
    expect(find.text('0.0'), findsNothing);
    expect(find.text('0.0 %'), findsNothing);
  });

  testWidgets('sin datos, el vacío ofrece actualizar y vuelve a pedir los indicadores', (t) async {
    var llamadas = 0;
    await montar(t, Rol.r04,
        repositorio: RepositorioTablero(() async {
          llamadas++;
          return llamadas == 1 ? indicadores(sinDatos: true) : indicadores();
        }));
    GoRouterAyuda.de(t).go('/tablero');
    await t.pumpAndSettle();

    expect(find.text('Sin datos para este mes'), findsOneWidget);
    await t.tap(find.text('Actualizar'));
    await t.pumpAndSettle();
    expect(llamadas, 2);
    expect(find.text('Horas de paro no planificado'), findsOneWidget);
  });

  testWidgets('con datos, muestra el mes y los indicadores con su formato', (t) async {
    await montar(t, Rol.r04,
        repositorio: RepositorioTablero(() async => indicadores(precision: null, parosSinCosto: 2)));
    GoRouterAyuda.de(t).go('/tablero');
    await t.pumpAndSettle();

    expect(find.text('octubre de 2026'), findsOneWidget);
    expect(find.text('Horas de paro no planificado'), findsOneWidget);
    expect(find.text('12.5'), findsOneWidget);
    expect(find.text('Disponibilidad'), findsOneWidget);
    expect(find.text('92.0 %'), findsOneWidget);
    expect(find.text('MTBF'), findsOneWidget);
    expect(find.text('34.2'), findsOneWidget);
    expect(find.text('MTTR'), findsOneWidget);
    expect(find.text('1.5'), findsOneWidget);
    expect(find.text('\$2400.00 MXN'), findsOneWidget);
    expect(find.text('2 paros son de máquinas sin costo por hora anotado.'), findsOneWidget);
    // Sin precisión reportada se muestra el guion, nunca un cero implícito.
    expect(find.text('Precisión de alertas'), findsOneWidget);
    expect(find.text('—'), findsOneWidget);
  });
}
