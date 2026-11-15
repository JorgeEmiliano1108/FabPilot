import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/l10n/textos.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/estados.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

import '../ayudas.dart';

class Registro {
  int vencidas = 0;
  final conexion = <bool>[];
}

ClienteApi cliente(MockClient http, Registro r, {String? token = 'acceso-1'}) {
  final almacen = AlmacenEnMemoria();
  if (token != null) almacen.guardar(acceso: token, refresco: 'r');
  return ClienteApi(base: 'https://proxy:8443', tokens: almacen, alVencerSesion: () => r.vencidas++, alCambiarConexion: r.conexion.add, cliente: http);
}

void main() {
  group('Cliente HTTP único (RNF-01, MASVS-AUTH)', () {
    test('solo llama a rutas bajo /api: cualquier otra es un error de programación', () async {
      final c = cliente(MockClient((_) async => h.Response('{}', 200)), Registro());
      expect(() => c.get('/v1/lecturas'), throwsArgumentError);
      expect(() => c.get('/ingesta/lecturas'), throwsArgumentError);
      expect(() => c.get('http://ms-telemetria:8000/api/x'), throwsArgumentError);
    });

    test('envía el token como Bearer y no lo mete en la URL', () async {
      late h.BaseRequest vista;
      final c = cliente(MockClient((p) async { vista = p; return h.Response('{"estado":"ok"}', 200); }), Registro());
      expect(await c.get('/api/v1/salud'), {'estado': 'ok'});
      expect(vista.headers['Authorization'], 'Bearer acceso-1');
      expect(vista.url.toString(), isNot(contains('acceso-1')));
    });

    test('401 avisa que la sesión venció y lo lanza (RF-01)', () async {
      final r = Registro();
      final c = cliente(MockClient((_) async => h.Response('{"detalle":"x"}', 401)), r);
      await expectLater(c.get('/api/v1/maquinas/'), throwsA(isA<SesionVencida>()));
      expect(r.vencidas, 1);
    });

    test('un 401 al iniciar sesión es «credenciales incorrectas», no sesión vencida', () async {
      final r = Registro();
      final c = cliente(MockClient((_) async => h.Response('{"detalle":"Credenciales"}', 401)), r, token: null);
      await expectLater(c.post('/api/v1/auth/token/', {'email': 'a', 'password': 'b'}), throwsA(isA<ErrorDelServidor>()));
      expect(r.vencidas, 0);
    });

    test('sin red: lanza SinConexion y marca la app sin conexión; al volver, la marca en línea', () async {
      final r = Registro();
      var falla = true;
      final c = cliente(MockClient((_) async => falla ? throw const SocketException('x') : h.Response('{}', 200)), r);
      await expectLater(c.get('/api/v1/salud'), throwsA(isA<SinConexion>()));
      falla = false;
      await c.get('/api/v1/salud');
      expect(r.conexion, [false, true]);
    });

    test('un error del servidor expone su texto humano y nunca el código en el mensaje', () async {
      final c = cliente(MockClient((_) async => h.Response('{"detalle":"No tienes permiso para esto."}', 403)), Registro());
      try {
        await c.get('/api/v1/maquinas/');
        fail('debía lanzar');
      } on ErrorDelServidor catch (e) {
        expect(e.detalle, 'No tienes permiso para esto.');
        expect(e.detalle, isNot(contains('403')));
      }
    });
  });

  group('Estados globales (DESIGN §7)', () {
    testWidgets('sesión vencida: diálogo SOBRE la pantalla en curso, sin navegar ni perder nada (RF-01)', (t) async {
      final c = await montar(t, Rol.r02);
      final antes = GoRouter.of(t.element(find.byType(Scaffold).first)).state.uri.path;
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsOneWidget);
      expect(GoRouter.of(t.element(find.byType(Scaffold).first)).state.uri.path, antes, reason: 'no debe cambiar de pantalla');
      expect(find.text(pyme), findsOneWidget, reason: 'la pantalla en curso sigue debajo');
      expect(c.read(sesionProvider).rol, Rol.r02);

      await t.enterText(find.byType(TextField), 'contrasena');
      await t.tap(find.text('Continuar'));
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsNothing);
      expect(c.read(sesionProvider).estado, EstadoSesion.activa);
    });

    testWidgets('DT-50: una contraseña incorrecta NO reautentica: el diálogo sigue y la sesión sigue vencida', (t) async {
      final c = await montar(t, Rol.r02);
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextField), 'incorrecta');
      await t.tap(find.text('Continuar'));
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsOneWidget);
      expect(find.text('Contraseña incorrecta. Inténtalo de nuevo.'), findsOneWidget);
      expect(c.read(sesionProvider).estado, EstadoSesion.vencida);
    });

    testWidgets('DT-50: sin verificador la reautenticación falla cerrada, nunca acepta', (t) async {
      final c = ProviderContainer();
      addTearDown(c.dispose);
      c.read(sesionProvider.notifier).iniciar(rol: Rol.r02, nombre: 'x', nombrePyme: 'y');
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpWidget(UncontrolledProviderScope(
        container: c,
        child: const MaterialApp(
          locale: Locale('es', 'MX'),
          localizationsDelegates: Textos.localizationsDelegates,
          supportedLocales: Textos.supportedLocales,
          home: CapaDeSesionVencida(child: SizedBox()),
        ),
      ));
      await t.enterText(find.byType(TextField), 'cualquiera');
      await t.tap(find.text('Continuar'));
      await t.pumpAndSettle();
      expect(c.read(sesionProvider).estado, EstadoSesion.vencida);
    });

    testWidgets('DT-51: «Cerrar sesión» llama al servicio de cierre (servidor y almacén), no solo reinicia el estado', (t) async {
      final servicio = ServicioFalso();
      await montar(t, Rol.r02, servicio: servicio);
      await t.tap(find.byIcon(Icons.menu));
      await t.pumpAndSettle();
      await t.tap(find.text('Cerrar sesión'));
      await t.pumpAndSettle();
      expect(servicio.cierres, 1);
    });

    testWidgets('el campo de contraseña de la reautenticación está oculto y tiene botón para mostrar (MASVS)', (t) async {
      final c = await montar(t, Rol.r02);
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();
      expect(t.widget<TextField>(find.byType(TextField)).obscureText, isTrue);
      await t.tap(find.byTooltip('Mostrar contraseña'));
      await t.pump();
      expect(t.widget<TextField>(find.byType(TextField)).obscureText, isFalse);
    });

    testWidgets('sin conexión: aparece el banner y desaparece al reconectar', (t) async {
      final c = await montar(t, Rol.r02);
      expect(find.textContaining('Sin conexión'), findsNothing);
      c.read(conexionProvider.notifier).fijar(false);
      await t.pumpAndSettle();
      expect(find.textContaining('Sin conexión'), findsOneWidget);
      c.read(conexionProvider.notifier).fijar(true);
      await t.pumpAndSettle();
      expect(find.textContaining('Sin conexión'), findsNothing);
    });
  });
}
