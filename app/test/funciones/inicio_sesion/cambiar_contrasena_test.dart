import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/inicio_sesion/presentacion/pantalla_cambiar_contrasena.dart';
import 'package:mantenimiento_predictivo/funciones/panel/presentacion/pantalla_panel.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

import '../../ayudas.dart';

const _nueva = 'una-clave-nueva-larga';

Finder _campo(String etiqueta) => find.widgetWithText(TextField, etiqueta);

Future<void> _llenar(WidgetTester t, {String actual = 'temporal-123456', String nueva = _nueva, String? repetida}) async {
  await t.enterText(_campo('Contraseña actual'), actual);
  await t.enterText(_campo('Contraseña nueva'), nueva);
  await t.enterText(_campo('Repite la contraseña nueva'), repetida ?? nueva);
  await t.ensureVisible(find.text('Guardar'));
  await t.tap(find.text('Guardar'));
  await t.pumpAndSettle();
}

void main() {
  testWidgets('con clave temporal no se llega a ninguna otra pantalla y al cambiarla se entra', (t) async {
    final servicio = ServicioFalso();
    final c = await montar(t, Rol.r05, servicio: servicio, debeCambiarClave: true);

    expect(find.byType(PantallaCambiarContrasena), findsOneWidget);
    expect(find.byType(PantallaPanel), findsNothing);
    GoRouterAyuda.de(t).go('/panel');
    await t.pumpAndSettle();
    expect(find.byType(PantallaPanel), findsNothing);

    await _llenar(t);

    expect(servicio.cambios, [('temporal-123456', _nueva)]);
    expect(c.read(sesionProvider).debeCambiarClave, isFalse);
    expect(find.byType(PantallaPanel), findsOneWidget);
  });

  testWidgets('con clave temporal se puede cerrar la sesión', (t) async {
    final servicio = ServicioFalso();
    await montar(t, Rol.r04, servicio: servicio, debeCambiarClave: true);

    await t.tap(find.text('Cerrar sesión'));
    await t.pumpAndSettle();

    expect(servicio.cierres, 1);
  });

  testWidgets('lo que se puede ver en el teléfono no se envía', (t) async {
    final servicio = ServicioFalso();
    await montar(t, Rol.r04, servicio: servicio, debeCambiarClave: true);

    await _llenar(t, nueva: 'corta');
    expect(find.text('Usa 12 caracteres o más.'), findsOneWidget);
    await _llenar(t, repetida: 'otra-distinta-larga');
    expect(find.text('Las dos contraseñas nuevas no coinciden.'), findsOneWidget);
    expect(servicio.cambios, isEmpty);
  });

  testWidgets('si el servidor la rechaza se explica y se sigue en la pantalla', (t) async {
    final servicio = ServicioFalso()..errorAlCambiar = ErrorDelServidor(400, 'La solicitud no es válida.');
    await montar(t, Rol.r04, servicio: servicio, debeCambiarClave: true);

    await _llenar(t);

    expect(find.textContaining('No se aceptó'), findsOneWidget);
    expect(find.byType(PantallaCambiarContrasena), findsOneWidget);
  });

  testWidgets('cualquier persona la cambia desde el menú y vuelve a donde estaba', (t) async {
    final servicio = ServicioFalso();
    await montar(t, Rol.r04, servicio: servicio);

    await t.tap(find.byTooltip('Abrir menú'));
    await t.pumpAndSettle();
    await t.ensureVisible(find.text('Cambiar mi contraseña'));
    await t.tap(find.text('Cambiar mi contraseña'));
    await t.pumpAndSettle();
    await _llenar(t);

    expect(servicio.cambios, hasLength(1));
    expect(find.byType(PantallaCambiarContrasena), findsNothing);
  });
}
