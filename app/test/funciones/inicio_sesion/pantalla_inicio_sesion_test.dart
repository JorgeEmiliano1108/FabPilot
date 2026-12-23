// Rebanada 4 / P1 (DESIGN.md §8) / RF-01 / DU-2: acceso con el servicio real de sesión sustituido por uno falso. Los mensajes nunca
// muestran códigos ni cuántos intentos quedan (el servidor no lo dice); la hora de desbloqueo sale de `Retry-After` si llega.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/funciones/inicio_sesion/datos/diagnostico.dart';
import 'package:mantenimiento_predictivo/funciones/inicio_sesion/presentacion/mensajes_de_acceso.dart';
import 'package:mantenimiento_predictivo/l10n/textos_es.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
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
  test('un error envuelto por Riverpod conserva su mensaje real (provider que no se pudo construir)', () {
    final c = ProviderContainer(overrides: [
      clienteApiProvider.overrideWith((ref) => throw StateError('API_URL vacía')),
    ]);
    addTearDown(c.dispose);
    Object? capturado;
    try {
      c.read(clienteApiProvider);
    } catch (e) {
      capturado = e;
    }
    expect(capturado, isNotNull);
    expect(
      mensajeDeAcceso(TextosEs(), capturado!, DateTime(2026, 12, 7)),
      'La app no está configurada para este servidor. Contacta al administrador de la aplicación.',
    );
  });

  testWidgets('muestra el nombre de la app, correo con teclado de correo y autocompletado, contraseña oculta y la ayuda', (t) async {
    await montarSinSesion(t, servicio: ServicioFalso());
    expect(find.text('FabPilot'), findsOneWidget);
    final correo = t.widget<TextField>(campo('Correo electrónico'));
    expect(correo.keyboardType, TextInputType.emailAddress);
    expect(correo.autofillHints, contains(AutofillHints.email));
    final contrasena = t.widget<TextField>(campo('Contraseña'));
    expect(contrasena.obscureText, isTrue);
    expect(contrasena.autofillHints, contains(AutofillHints.password));
    expect(find.text('¿Problemas para entrar?'), findsOneWidget);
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

  testWidgets('el Técnico entra a Paros', (t) async {
    await montarSinSesion(t, servicio: ServicioFalso(), rolAlEntrar: Rol.r04);
    await acceder(t);
    expect(rutaActual(t), '/paros');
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

  testWidgets('sin red: mensaje humano, nunca un código', (t) async {
    final s = ServicioFalso()..errorAlIniciar = SinConexion();
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.text('No hay conexión. Revisa tu red e inténtalo de nuevo.'), findsOneWidget);
  });

  testWidgets('una respuesta que la app no entiende se explica: no se disfraza de contraseña mala', (t) async {
    final s = ServicioFalso()..errorAlIniciar = RespuestaInesperada();
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.text('El servidor respondió algo inesperado. Inténtalo de nuevo o actualiza la app.'), findsOneWidget);
    // Un cuerpo que no es JSON (p. ej. la página HTML de error de un proxy) llega como FormatException.
    s.errorAlIniciar = const FormatException('Unexpected character');
    await acceder(t);
    expect(find.text('El servidor respondió algo inesperado. Inténtalo de nuevo o actualiza la app.'), findsOneWidget);
  });

  testWidgets('si el teléfono no puede guardar la sesión, lo dice en vez del mensaje genérico', (t) async {
    final s = ServicioFalso()..errorAlIniciar = PlatformException(code: 'error', message: 'Keystore');
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.text('No pudimos guardar tu sesión en este teléfono. Inténtalo de nuevo.'), findsOneWidget);
    expect(find.text('No pudimos iniciar sesión. Inténtalo de nuevo.'), findsNothing);
  });

  testWidgets('un 5xx del servidor se explica: no está disponible, sin códigos ni detalle técnico', (t) async {
    final s = ServicioFalso()..errorAlIniciar = ErrorDelServidor(503, 'Service Unavailable');
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(find.text('El servidor no está disponible en este momento. Inténtalo de nuevo en un minuto.'), findsOneWidget);
    expect(find.textContaining('503'), findsNothing);
    expect(find.textContaining('Service'), findsNothing);
  });

  testWidgets('una build sin API_URL lo dice: no lo disfraza de credenciales incorrectas', (t) async {
    final s = ServicioFalso()
      ..errorAlIniciar = StateError('API_URL debe ser una URL HTTPS absoluta al proxy C-02; recibido: "".');
    await montarSinSesion(t, servicio: s);
    await acceder(t);
    expect(
      find.text('La app no está configurada para este servidor. Contacta al administrador de la aplicación.'),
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

  ClienteApi clienteSaludable() => ClienteApi(
        base: 'https://proxy:8443',
        tokens: AlmacenEnMemoria(),
        alVencerSesion: () {},
        alCambiarConexion: (_) {},
        cliente: MockClient((_) async => h.Response('{"estado":"ok"}', 200)),
      );

  testWidgets('la ayuda explica cómo entrar sin mostrar servidor, versión ni el detalle del error', (t) async {
    final s = ServicioFalso()..errorAlIniciar = ErrorDelServidor(502, 'Bad Gateway');
    await montarSinSesion(t, servicio: s, ahora: DateTime(2026, 12, 7, 16, 45), overrides: [
      infoDeLaAppProvider.overrideWith((ref) async =>
          const InfoDeLaApp(version: '0.1.1', numeroDeCompilacion: '2', paquete: 'mx.fabpilot.mantenimiento_predictivo')),
      entornoDelTelefonoProvider.overrideWithValue('Android 14 (SDK 34)'),
      clienteApiProvider.overrideWithValue(clienteSaludable()),
    ]);
    await acceder(t);
    // El banner ya explica el 502 en lenguaje humano; la ayuda no añade nada técnico.
    expect(find.text('El servidor no está disponible en este momento. Inténtalo de nuevo en un minuto.'), findsOneWidget);
    await t.tap(find.text('¿Problemas para entrar?'));
    await t.pumpAndSettle();
    expect(find.text('Ayuda para entrar'), findsOneWidget);
    expect(find.text('Revisa que tengas conexión a internet.'), findsOneWidget);
    expect(find.text('Escribe el correo y la contraseña de tu PYME.'), findsOneWidget);
    expect(find.text('Si sigue fallando, contacta al administrador de la aplicación.'), findsOneWidget);
    expect(find.text('Último error'), findsOneWidget);
    // El mismo mensaje humano del banner, ahora también dentro de la ayuda (una copia más).
    expect(find.text('El servidor no está disponible en este momento. Inténtalo de nuevo en un minuto.'), findsNWidgets(2));
    expect(find.textContaining('10.0.2.2'), findsNothing);
    expect(find.textContaining('FabPilot 0.1.1'), findsNothing);
    expect(find.textContaining('Android 14'), findsNothing);
    expect(find.textContaining('HTTP 502'), findsNothing);
    expect(find.textContaining('Bad Gateway'), findsNothing);
    await t.tap(find.text('Probar conexión'));
    await t.pumpAndSettle();
    expect(find.text('El servidor respondió.'), findsOneWidget);
  });

  testWidgets('copiar el informe de soporte lleva versión y error, sin correo ni contraseña', (t) async {
    final copiado = <String>[];
    t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (llamada) async {
      if (llamada.method == 'Clipboard.setData') copiado.add((llamada.arguments as Map)['text'] as String? ?? '');
      return null;
    });
    addTearDown(() => t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, null));
    final s = ServicioFalso()..errorAlIniciar = CredencialesIncorrectas();
    await montarSinSesion(t, servicio: s, overrides: [
      infoDeLaAppProvider.overrideWith((ref) async =>
          const InfoDeLaApp(version: '0.1.1', numeroDeCompilacion: '2', paquete: 'mx.fabpilot.mantenimiento_predictivo')),
    ]);
    await acceder(t);
    await t.tap(find.text('¿Problemas para entrar?'));
    await t.pumpAndSettle();
    await t.tap(find.text('Copiar informe para soporte'));
    await t.pumpAndSettle();
    expect(copiado.single, contains('FabPilot 0.1.1 (2)'));
    expect(copiado.single, contains('Correo o contraseña incorrectos.'));
    expect(copiado.single, isNot(contains('laura@pyme.mx')));
    expect(copiado.single, isNot(contains('secreta')));
  });

  testWidgets('el informe copiado en release no ecoa el cuerpo del servidor ni tipos internos', (t) async {
    final copiado = <String>[];
    t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (llamada) async {
      if (llamada.method == 'Clipboard.setData') copiado.add((llamada.arguments as Map)['text'] as String? ?? '');
      return null;
    });
    addTearDown(() => t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, null));
    final s = ServicioFalso()..errorAlIniciar = ErrorDelServidor(500, 'Traceback: SELECT * FROM pymes');
    await montarSinSesion(t, servicio: s, overrides: [
      modoDeDepuracionProvider.overrideWithValue(false),
      infoDeLaAppProvider.overrideWith((ref) async =>
          const InfoDeLaApp(version: '0.1.1', numeroDeCompilacion: '2', paquete: 'mx.fabpilot.mantenimiento_predictivo')),
    ]);
    await acceder(t);
    await t.tap(find.text('¿Problemas para entrar?'));
    await t.pumpAndSettle();
    await t.tap(find.text('Copiar informe para soporte'));
    await t.pumpAndSettle();
    expect(copiado.single, contains('HTTP 500'));
    expect(copiado.single, isNot(contains('Traceback')));
    expect(copiado.single, isNot(contains('SELECT')));
    expect(copiado.single, isNot(contains('ErrorDelServidor')));
  });

  testWidgets('en depuración el informe conserva el detalle técnico para quien desarrolla', (t) async {
    final copiado = <String>[];
    t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (llamada) async {
      if (llamada.method == 'Clipboard.setData') copiado.add((llamada.arguments as Map)['text'] as String? ?? '');
      return null;
    });
    addTearDown(() => t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, null));
    final s = ServicioFalso()..errorAlIniciar = ErrorDelServidor(500, 'Traceback: SELECT * FROM pymes');
    await montarSinSesion(t, servicio: s, overrides: [
      modoDeDepuracionProvider.overrideWithValue(true),
      infoDeLaAppProvider.overrideWith((ref) async =>
          const InfoDeLaApp(version: '0.1.1', numeroDeCompilacion: '2', paquete: 'mx.fabpilot.mantenimiento_predictivo')),
    ]);
    await acceder(t);
    await t.tap(find.text('¿Problemas para entrar?'));
    await t.pumpAndSettle();
    await t.tap(find.text('Copiar informe para soporte'));
    await t.pumpAndSettle();
    expect(copiado.single, contains('HTTP 500'));
    expect(copiado.single, contains('Traceback'));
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
