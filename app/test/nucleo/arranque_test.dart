// DT-105: el primer frame no espera a la red. Mientras se restaura la sesión se pinta un estado de carga.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/arranque.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/restauracion.dart';

class _RestauracionManual implements RestauracionDeSesion {
  final completador = Completer<void>();
  @override
  Future<void> restaurar() => completador.future;
}

void main() {
  testWidgets('con la restauración pendiente el primer frame ya pinta la carga', (tester) async {
    final restauracion = _RestauracionManual();
    await tester.pumpWidget(ProviderScope(
      overrides: [restauracionDeSesionProvider.overrideWithValue(restauracion)],
      child: const Arranque(construirApp: _appDePrueba),
    ));

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(find.text('app lista'), findsNothing);
  });

  testWidgets('al terminar la restauración entra la aplicación', (tester) async {
    final restauracion = _RestauracionManual();
    await tester.pumpWidget(ProviderScope(
      overrides: [restauracionDeSesionProvider.overrideWithValue(restauracion)],
      child: const Arranque(construirApp: _appDePrueba),
    ));

    restauracion.completador.complete();
    await tester.pump();
    await tester.pump();

    expect(find.text('app lista'), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('si la restauración falla igual entra la aplicación (falla cerrada: sin sesión)', (tester) async {
    final restauracion = _RestauracionManual();
    await tester.pumpWidget(ProviderScope(
      overrides: [restauracionDeSesionProvider.overrideWithValue(restauracion)],
      child: const Arranque(construirApp: _appDePrueba),
    ));

    restauracion.completador.completeError(StateError('boom'));
    await tester.pump();
    await tester.pump();

    expect(find.text('app lista'), findsOneWidget);
  });
}

Widget _appDePrueba() => const MaterialApp(home: Text('app lista'));
