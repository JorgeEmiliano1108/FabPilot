// Rebanada 4 / P1 (DESIGN.md §8) / RF-01 / DU-2: acceso con el servicio real de sesión sustituido por uno falso. Los mensajes nunca
// muestran códigos ni cuántos intentos quedan (el servidor no lo dice); la hora de desbloqueo sale de `Retry-After` si llega.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../../ayudas.dart';

Finder campo(String etiqueta) => find.widgetWithText(TextField, etiqueta);

Future<void> acceder(WidgetTester t, {String correo = 'laura@pyme.mx', String contrasena = 'secreta'}) async {
  await t.enterText(campo('Correo electrónico'), correo);
  await t.enterText(campo('Contraseña'), contrasena);
  await t.tap(find.widgetWithText(BotonPrincipal, 'Iniciar sesión'));
  await t.pumpAndSettle();
}

String rutaActual(WidgetTester t) => GoRouter.of(t.element(find.byType(Scaffold).first)).state.uri.path;

void main() {
  testWidgets('muestra el nombre de la app, correo con teclado de correo y autocompletado, contraseña oculta y la ayuda', (t) async {
    await montarSinSesion(t, servicio: ServicioFalso());
    expect(find.text('FabPilot'), findsOneWidget);
    final correo = t.widget<TextField>(campo('Correo electrónico'));
    expect(correo.keyboardType, TextInputType.emailAddress);
    expect(correo.autofillHints, contains(AutofillHints.email));
    final contrasena = t.widget<TextField>(campo('Contraseña'));
    expect(contrasena.obscureText, isTrue);
    expect(contrasena.autofillHints, contains(AutofillHints.password));
    expect(find.text('¿Problemas para entrar? Contacta a tu administrador.'), findsOneWidget);
    await cumpleAccesibilidadDeLaApp(t);
  });

  testWidgets('un correo mal escrito se marca junto al campo y no llama al servidor', (t) async {
    final s = ServicioFalso();
    await montarSinSesion(t, servicio: s);
    await acceder(t, correo: 'laura.pyme.mx');
    expect(find.text('Escribe un correo válido, como nombre@empresa.com'), findsOneWidget);
    expect(s.intentos, isEmpty);
  });

  testWidgets('sin contraseña se marca junto al campo y no llama al servidor', (t) async {
    final s = ServicioFalso();
    await montarSinSesion(t, servicio: s);
    await acceder(t, contrasena: '');
    expect(find.text('Escribe tu contraseña.'), findsOneWidget);
    expect(s.intentos, isEmpty);
  });

  testWidgets('con éxito entra a la pantalla inicial de su rol, con el correo recortado', (t) async {
    final s = ServicioFalso();
    final c = await montarSinSesion(t, servicio: s, rolAlEntrar: Rol.r04);
    await acceder(t, correo: '  laura@pyme.mx  ');
    expect(s.intentos.single, ('laura@pyme.mx', 'secreta'));
    expect(c.read(sesionProvider).estado, EstadoSesion.activa);
    expect(rutaActual(t), '/paros');
  });

  testWidgets('el Administrador entra a Máquinas', (t) async {
    await montarSinSesion(t, servicio: ServicioFalso(), rolAlEntrar: Rol.r01);
    await acceder(t);
    expect(rutaActual(t), '/maquinas');
  });

  testWidgets('credenciales incorrectas: mensaje sin contar intentos, borra la contraseña y conserva el correo', (t) async {
    final s = ServicioFalso()..errorAlIniciar = CredencialesIncorrectas();
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.widgetWithText(BannerDeEstado, 'Correo o contraseña incorrectos.'), findsOneWidget);
    expect(find.textContaining('intento'), findsNothing);
    expect(t.widget<TextField>(campo('Contraseña')).controller!.text, isEmpty);
    expect(t.widget<TextField>(campo('Correo electrónico')).controller!.text, 'laura@pyme.mx');
    expect(rutaActual(t), '/inicio-sesion');
  });

  testWidgets('cuenta bloqueada con Retry-After: dice la hora de desbloqueo', (t) async {
    final s = ServicioFalso()..errorAlIniciar = CuentaBloqueada(const Duration(minutes: 15));
    await montarSinSesion(t, servicio: s, ahora: DateTime(2026, 11, 14, 14, 30));
    await acceder(t);
    expect(find.text('Tu cuenta está bloqueada por un tiempo. Intenta de nuevo a las 14:45.'), findsOneWidget);
  });

  testWidgets('cuenta bloqueada sin Retry-After: no inventa una hora', (t) async {
    final s = ServicioFalso()..errorAlIniciar = CuentaBloqueada();
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.text('Tu cuenta está bloqueada por un tiempo. Inténtalo más tarde.'), findsOneWidget);
  });

  testWidgets('sin red y ante un error del servidor: mensaje humano, nunca un código', (t) async {
    final s = ServicioFalso()..errorAlIniciar = SinConexion();
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.text('No hay conexión. Revisa tu red e inténtalo de nuevo.'), findsOneWidget);
    s.errorAlIniciar = ErrorDelServidor(500, 'Internal Server Error');
    await acceder(t);
    expect(find.text('No pudimos iniciar sesión. Inténtalo de nuevo.'), findsOneWidget);
    expect(find.textContaining('500'), findsNothing);
    expect(find.textContaining('Internal'), findsNothing);
  });

  testWidgets('una build sin API_URL lo dice: no lo disfraza de credenciales incorrectas', (t) async {
    final s = ServicioFalso()
      ..errorAlIniciar = StateError('API_URL debe ser una URL HTTPS absoluta al proxy C-02; recibido: "".');
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(
      find.text('La app no está configurada para este servidor. Contacta a tu administrador.'),
      findsOneWidget,
    );
    expect(find.text('Correo o contraseña incorrectos.'), findsNothing);
  });

  testWidgets('timeout al iniciar sesión: dice que el servidor está despertando, no que no hay red', (t) async {
    final s = ServicioFalso()..errorAlIniciar = TiempoAgotado();
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.text('El servidor está despertando. Espera un momento e inténtalo de nuevo.'), findsOneWidget);
    expect(find.text('No hay conexión. Revisa tu red e inténtalo de nuevo.'), findsNothing);
  });

  testWidgets('mientras se envía, el botón no responde a un segundo toque y anuncia que está en curso', (t) async {
    final s = ServicioFalso()..esperaAlIniciar = Completer<void>();
    await montarSinSesion(t, servicio: s);
    await t.enterText(campo('Correo electrónico'), 'laura@pyme.mx');
    await t.enterText(campo('Contraseña'), 'secreta');
    await t.tap(find.widgetWithText(BotonPrincipal, 'Iniciar sesión'));
    await t.pump();
    await t.tap(find.byType(BotonPrincipal), warnIfMissed: false);
    await t.pump();
    expect(s.intentos, hasLength(1));
    expect(find.bySemanticsLabel('Iniciar sesión, en curso'), findsOneWidget);
    s.esperaAlIniciar!.complete();
    await t.pumpAndSettle();
  });

  for (final (nombre, escala, error) in [('normal', 1.0, null), ('error', 1.0, CredencialesIncorrectas()), ('texto200', 2.0, null)]) {
    testWidgets('golden P1 $nombre', (t) async {
      final s = ServicioFalso()..errorAlIniciar = error;
      await montarSinSesion(t, servicio: s, escala: escala);
      if (error != null) await acceder(t);
      await expectLater(find.byType(MaterialApp), matchesGoldenFile('goldens/p1_$nombre.png'));
    });
  }
}

Future<void> cumpleAccesibilidadDeLaApp(WidgetTester t) async {
  final manejo = t.ensureSemantics();
  await expectLater(t, meetsGuideline(androidTapTargetGuideline));
  await expectLater(t, meetsGuideline(labeledTapTargetGuideline));
  await expectLater(t, meetsGuideline(textContrastGuideline));
  manejo.dispose();
}
