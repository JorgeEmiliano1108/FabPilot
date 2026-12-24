// DT-105: el primer frame no espera a la red. Mientras se restaura la sesión se pinta un estado de carga.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/arranque.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/restauracion.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tema.dart';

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

  testWidgets('en modo oscuro la carga no destella en blanco y usa el color de la marca', (tester) async {
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);
    await tester.pumpWidget(ProviderScope(
      overrides: [restauracionDeSesionProvider.overrideWithValue(_RestauracionManual())],
      child: const Arranque(construirApp: _appDePrueba),
    ));

    final tema = Theme.of(tester.element(find.byType(CircularProgressIndicator)));
    expect(tema.colorScheme.primary, construirTema(Brightness.dark).colorScheme.primary);
    expect(tema.brightness, Brightness.dark);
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
