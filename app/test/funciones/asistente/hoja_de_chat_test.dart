// S6 · Hoja del Asistente: con el teclado abierto, la acción de enviar debe quedar
// por encima del teclado y dentro de la hoja. Se prueba la hoja por su interfaz
// pública (`mostrarHojaDeChat`) sin depender de la pantalla que la abre.
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/asistente/presentacion/hoja_de_chat.dart';
import 'package:mantenimiento_predictivo/l10n/textos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tema.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';

import '../../ayudas.dart';

Future<void> montarHoja(WidgetTester t, {Size tam = const Size(412, 915)}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(retry: (_, _) => null, overrides: [
    repositorioApiProvider.overrideWithValue(RepositorioVacio()),
  ]);
  addTearDown(c.dispose);
  await t.pumpWidget(UncontrolledProviderScope(
    container: c,
    child: MaterialApp(
      theme: construirTema(Brightness.light),
      locale: const Locale('es', 'MX'),
      localizationsDelegates: Textos.localizationsDelegates,
      supportedLocales: Textos.supportedLocales,
      home: Scaffold(
        body: Consumer(builder: (context, ref, _) => Center(
          child: TextButton(
            onPressed: () => mostrarHojaDeChat(context, ref, contextoTipo: 'alerta', contextoId: 42),
            child: const Text('abrir asistente'),
          ),
        )),
      ),
    ),
  ));
  await t.tap(find.text('abrir asistente'));
  await t.pumpAndSettle();
}

/// Abre el teclado simulado tras enfocar el campo de la pregunta.
Future<void> abrirTeclado(WidgetTester t, double alto) async {
  await t.tap(find.byType(TextField).first);
  await t.pump();
  t.view.viewInsets = FakeViewPadding(bottom: alto);
  await t.pumpAndSettle();
}

void main() {
  testWidgets('con el teclado abierto, «Enviar pregunta» queda sobre el teclado', (t) async {
    await montarHoja(t);
    await abrirTeclado(t, 320);

    final boton = t.getRect(find.widgetWithText(BotonPrincipal, 'Enviar pregunta'));
    final altoVentana = t.view.physicalSize.height / t.view.devicePixelRatio;
    expect(t.takeException(), isNull);
    expect(boton.bottom, lessThanOrEqualTo(altoVentana - 320 + 0.5),
        reason: 'el teclado tapa la acción de enviar (${boton.bottom} > ${altoVentana - 320})');
  });

  testWidgets('en pantalla pequeña, «Enviar pregunta» sigue sobre el teclado', (t) async {
    await montarHoja(t, tam: const Size(360, 640));
    await abrirTeclado(t, 300);

    final boton = t.getRect(find.widgetWithText(BotonPrincipal, 'Enviar pregunta'));
    final altoVentana = t.view.physicalSize.height / t.view.devicePixelRatio;
    expect(t.takeException(), isNull);
    expect(boton.bottom, lessThanOrEqualTo(altoVentana - 300 + 0.5),
        reason: 'el teclado tapa la acción de enviar en pantalla pequeña');
  });
}
