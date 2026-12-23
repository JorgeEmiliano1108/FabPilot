import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/l10n/textos.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/async.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/estado_de_pantalla.dart' as estado;
import 'package:mantenimiento_predictivo/nucleo/estados/estados.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/rutas_de_auth.dart';
import 'package:mantenimiento_predictivo/nucleo/registro/registro.dart' as registro_app;
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

import '../ayudas.dart';

class Registro {
  int vencidas = 0;
  final conexion = <bool>[];
}

ClienteApi cliente(MockClient http, Registro r, {String? token = 'acceso-1', AlmacenDeTokens? almacen}) {
  final t = almacen ?? AlmacenEnMemoria();
  if (token != null) t.guardar(acceso: token, refresco: 'r');
  return ClienteApi(base: 'https://proxy:8443', tokens: t, alVencerSesion: () => r.vencidas++, alCambiarConexion: r.conexion.add, cliente: http);
}

void main() {
  group('Base del proxy (F-02, RNF-01)', () {
    test('sin API_URL falla cerrado con un mensaje accionable', () {
      expect(
        () => validarUrlDelProxy(''),
        throwsA(isA<StateError>().having((e) => e.message, 'mensaje', contains('--dart-define=API_URL'))),
      );
    });

    test('solo acepta una URL HTTPS absoluta, sin consulta ni fragmento', () {
      for (final malo in ['http://proxy:8443', 'proxy:8443', '/api', 'https://', 'https://proxy:8443?x=1', 'https://proxy:8443#x']) {
        expect(() => validarUrlDelProxy(malo), throwsStateError, reason: malo);
      }
    });

    test('normaliza las barras finales para que las rutas no lleven //', () {
      expect(validarUrlDelProxy('https://10.0.2.2:8443/'), 'https://10.0.2.2:8443');
      expect(validarUrlDelProxy('https://10.0.2.2:8443///'), 'https://10.0.2.2:8443');
    });
  });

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

    test('un 429 trae la espera de Retry-After en segundos; sin cabecera o con otra cosa, null (DU-2)', () async {
      Future<ErrorDelServidor> error(Map<String, String> cabeceras) async {
        final c = cliente(MockClient((_) async => h.Response('{"detalle":"Demasiados intentos"}', 429, headers: cabeceras)), Registro(), token: null);
        try {
          await c.post('/api/v1/auth/token/', {'email': 'a', 'password': 'b'});
        } on ErrorDelServidor catch (e) {
          return e;
        }
        throw StateError('debía lanzar');
      }
      expect((await error({'retry-after': '900'})).reintentarEn, const Duration(seconds: 900));
      expect((await error({})).reintentarEn, isNull);
      expect((await error({'retry-after': 'Wed, 21 Oct 2026 07:28:00 GMT'})).reintentarEn, isNull);
      expect((await error({'retry-after': '-5'})).reintentarEn, isNull);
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

    test('arranque en frío: un timeout se reintenta una vez con más margen y la petición entra', () async {
      final r = Registro();
      var intentos = 0;
      final c = cliente(MockClient((_) async {
        intentos++;
        if (intentos == 1) throw TimeoutException('servidor frío');
        return h.Response('{"estado":"ok"}', 200);
      }), r);
      expect(await c.get('/api/v1/salud'), {'estado': 'ok'});
      expect(intentos, 2);
    });

    test('timeout tras el reintento: TiempoAgotado, no SinConexion', () async {
      final c = cliente(MockClient((_) async => throw TimeoutException('servidor frío')), Registro());
      await expectLater(c.get('/api/v1/salud'), throwsA(isA<TiempoAgotado>()));
    });

    test('un timeout de POST no se reintenta: un alta no se duplica', () async {
      // Solo GET/HEAD son idempotentes: reintentar un POST a ciegas puede crear dos máquinas, dos pagos o dos paros.
      var intentos = 0;
      final c = cliente(MockClient((_) async {
        intentos++;
        throw TimeoutException('servidor frío');
      }), Registro());
      await expectLater(c.post('/api/v1/maquinas/', {}), throwsA(isA<TiempoAgotado>()));
      expect(intentos, 1);
    });

    test('los miembros del problema no se confunden con campos del formulario', () async {
      final c = cliente(MockClient((_) async => h.Response(
          '{"type":"about:blank","title":"Forbidden","status":403,"detail":"No puedes."}',
          403,
          headers: {'content-type': 'application/problem+json'})), Registro());
      try {
        await c.get('/api/v1/maquinas/');
        fail('debía lanzar');
      } on ErrorDelServidor catch (e) {
        expect(e.erroresPorCampo, isEmpty);
      }
    });

    test('cada petición lleva su X-Request-ID y se registra sin token ni cuerpo', () async {
      final ids = <String>[];
      final lineas = <String>[];
      final c = ClienteApi(
        base: 'https://proxy:8443',
        tokens: AlmacenEnMemoria()..guardar(acceso: 'acceso-1', refresco: 'r'),
        alVencerSesion: () {}, alCambiarConexion: (_) {},
        cliente: MockClient((p) async {
          ids.add(p.headers['X-Request-ID'] ?? '');
          return h.Response('{"a":1}', 200);
        }),
        registro: registro_app.Registro(salida: lineas.add),
      );
      await c.get('/api/v1/maquinas/');
      await c.get('/api/v1/maquinas/');

      expect(ids, hasLength(2));
      expect(ids.toSet(), hasLength(2));
      expect(ids.every((i) => RegExp(r'^[0-9a-f]{32}$').hasMatch(i)), isTrue);
      final ultimo = jsonDecode(lineas.last) as Map;
      expect(ultimo['evento'], 'http');
      expect(ultimo['request_id'], ids.last);
      expect(ultimo['estado'], 200);
      expect(lineas.join(), isNot(contains('acceso-1')));
    });

    test('un 502 con HTML del proxy da ErrorDelServidor, no FormatException', () async {
      final c = cliente(MockClient((_) async => h.Response('<html>Bad Gateway</html>', 502)), Registro());
      await expectLater(c.get('/api/v1/maquinas/'),
          throwsA(isA<ErrorDelServidor>().having((e) => e.estado, 'estado', 502)));
    });

    test('un 500 al refrescar conserva los tokens y no cierra la sesión', () async {
      // Un fallo del servidor no es prueba de que la sesión haya muerto: borrar los tokens expulsa a la persona.
      final almacen = AlmacenEnMemoria();
      final r = Registro();
      final c = cliente(MockClient((peticion) async {
        if (peticion.url.path == RutasDeAuth.refresco) return h.Response('{}', 500);
        return h.Response('{"detail":"token vencido"}', 401);
      }), r, almacen: almacen);
      await expectLater(c.get('/api/v1/maquinas/'), throwsA(isA<ErrorDelServidor>()));
      expect(await almacen.leerAcceso(), 'acceso-1');
      expect(r.vencidas, 0);
    });

    test('TLS no confiable: ErrorDeCertificado, no SinConexion', () async {
      final c = cliente(MockClient((_) async => throw HandshakeException('certificado')), Registro());
      await expectLater(c.get('/api/v1/salud'), throwsA(isA<ErrorDeCertificado>()));
    });

    test('estado de pantalla: timeout y TLS no se disfrazan de «sin conexión»', () {
      final lento = estadoDesdeAsync<int>(AsyncValue.error(TiempoAgotado(), StackTrace.empty));
      expect(lento, isA<estado.ErrorDePantalla<int>>());
      expect((lento as estado.ErrorDePantalla<int>).mensaje, 'El servidor está despertando. Espera un momento e inténtalo de nuevo.');

      final tls = estadoDesdeAsync<int>(AsyncValue.error(ErrorDeCertificado(), StackTrace.empty));
      expect(tls, isA<estado.ErrorDePantalla<int>>());
      expect((tls as estado.ErrorDePantalla<int>).mensaje, 'No pudimos verificar el servidor. Revisa la fecha y hora de tu teléfono.');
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

    test('un 400 con errores por campo los conserva para pintarlos junto al campo', () async {
      final c = cliente(
        MockClient((_) async => h.Response(
            '{"type":"about:blank","title":"Bad Request","status":400,"detail":"Revisa los datos.","causa":["La causa es obligatoria."]}',
            400,
            headers: {'content-type': 'application/problem+json'})),
        Registro(),
      );
      try {
        await c.post('/api/v1/paros/', {});
        fail('debía lanzar');
      } on ErrorDelServidor catch (e) {
        expect(e.detalle, 'Revisa los datos.');
        expect(e.erroresPorCampo['causa'], ['La causa es obligatoria.']);
        expect(e.mensajeDeCampo('causa'), 'La causa es obligatoria.');
        expect(e.mensajeDeCampo('fin'), isNull);
      }
    });

    test('un 422 de problem+json con `campos` en lista marca los campos sin inventar mensajes', () async {
      final c = cliente(
        MockClient((_) async => h.Response(
            '{"type":"about:blank","title":"Unprocessable Entity","status":422,"detail":"La solicitud no es valida.","campos":["causa","fin"]}',
            422,
            headers: {'content-type': 'application/problem+json'})),
        Registro(),
      );
      try {
        await c.post('/api/v1/paros/', {});
        fail('debía lanzar');
      } on ErrorDelServidor catch (e) {
        expect(e.detalle, 'La solicitud no es valida.');
        expect(e.erroresPorCampo.keys, containsAll(['causa', 'fin']));
        expect(e.mensajeDeCampo('causa'), isNull); // el servidor no devuelve el mensaje del validador
      }
    });

    test('un 422 con `campos` como objeto marca cada campo con sus mensajes', () async {
      // H-08: forma canónica del núcleo `{campo: [mensajes]}`; la lista sigue aceptándose durante la transición.
      final c = cliente(
        MockClient((_) async => h.Response(
            '{"type":"about:blank","title":"Unprocessable Entity","status":422,"detail":"La solicitud no es valida.","campos":{"causa":[],"fin":[]}}',
            422,
            headers: {'content-type': 'application/problem+json'})),
        Registro(),
      );
      try {
        await c.post('/api/v1/paros/', {});
        fail('debía lanzar');
      } on ErrorDelServidor catch (e) {
        expect(e.erroresPorCampo.keys, containsAll(['causa', 'fin']));
        expect(e.erroresPorCampo.containsKey('campos'), isFalse);
      }
    });
  });

  group('Refresh serializado (S8a): un solo refresh a la vez', () {
    h.Response json(String cuerpo, [int estado = 200]) => h.Response(cuerpo, estado, headers: {'content-type': 'application/json'});

    test('un 401 se recupera con el refresh y reintenta una vez con el acceso nuevo', () async {
      final almacen = AlmacenEnMemoria();
      var protegidas = 0, refrescos = 0;
      final c = cliente(MockClient((p) async {
        if (p.url.path == '/api/v1/auth/refresh/') {
          refrescos++;
          return json('{"access":"acceso-2","refresh":"refresco-2"}');
        }
        protegidas++;
        return p.headers['Authorization'] == 'Bearer acceso-2' ? json('{"estado":"ok"}') : json('{"detalle":"vencido"}', 401);
      }), Registro(), almacen: almacen);
      expect(await c.get('/api/v1/maquinas/'), {'estado': 'ok'});
      expect((refrescos, protegidas), (1, 2));
      expect(await almacen.leerAcceso(), 'acceso-2');
      expect(await almacen.leerRefresco(), 'refresco-2');
    });

    test('dos 401 a la vez comparten un solo refresh: el servidor lo rota y el segundo lo quemaría', () async {
      final terminar = Completer<void>();
      var refrescos = 0;
      final c = cliente(MockClient((p) async {
        if (p.url.path == '/api/v1/auth/refresh/') {
          refrescos++;
          await terminar.future;
          return json('{"access":"acceso-2","refresh":"refresco-2"}');
        }
        return p.headers['Authorization'] == 'Bearer acceso-2' ? json('{}') : json('{"detalle":"vencido"}', 401);
      }), Registro());
      final pendientes = Future.wait([c.get('/api/v1/maquinas/'), c.get('/api/v1/paros/')]);
      await Future<void>.delayed(const Duration(milliseconds: 20));
      terminar.complete();
      await pendientes;
      expect(refrescos, 1);
    });

    test('si el servidor ya no acepta el refresh: borra los tokens, marca la sesión vencida y no reintenta', () async {
      final almacen = AlmacenEnMemoria();
      final r = Registro();
      var protegidas = 0, refrescos = 0;
      final c = cliente(MockClient((p) async {
        if (p.url.path == '/api/v1/auth/refresh/') {
          refrescos++;
          return json('{"detalle":"inválido"}', 401);
        }
        protegidas++;
        return json('{"detalle":"vencido"}', 401);
      }), r, almacen: almacen);
      await expectLater(c.get('/api/v1/maquinas/'), throwsA(isA<SesionVencida>()));
      expect((refrescos, protegidas, r.vencidas), (1, 1, 1));
      expect(await almacen.leerAcceso(), isNull);
      expect(await almacen.leerRefresco(), isNull);
    });

    test('sin red al refrescar: SinConexion y los tokens se conservan para reintentar', () async {
      final almacen = AlmacenEnMemoria();
      final c = cliente(MockClient((p) async {
        if (p.url.path == '/api/v1/auth/refresh/') throw const SocketException('sin red');
        return json('{"detalle":"vencido"}', 401);
      }), Registro(), almacen: almacen);
      await expectLater(c.get('/api/v1/maquinas/'), throwsA(isA<SinConexion>()));
      expect(await almacen.leerAcceso(), 'acceso-1');
      expect(await almacen.leerRefresco(), 'r');
    });

    test('timeout al refrescar: TiempoAgotado y los tokens se conservan para reintentar', () async {
      final almacen = AlmacenEnMemoria();
      final c = cliente(MockClient((p) async {
        if (p.url.path == '/api/v1/auth/refresh/') throw TimeoutException('servidor frío');
        return json('{"detalle":"vencido"}', 401);
      }), Registro(), almacen: almacen);
      await expectLater(c.get('/api/v1/maquinas/'), throwsA(isA<TiempoAgotado>()));
      expect(await almacen.leerAcceso(), 'acceso-1');
      expect(await almacen.leerRefresco(), 'r');
    });
  });

  // La pantalla de fondo puede tener otros campos; el diálogo de reautenticación se identifica por su etiqueta.
  final campoDeContrasena =
      find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Contraseña');

  group('Estados globales (DESIGN §7)', () {
    testWidgets('sesión vencida: diálogo SOBRE la pantalla en curso, sin navegar ni perder nada (RF-01)', (t) async {
      final c = await montar(t, Rol.r04);
      final antes = GoRouter.of(t.element(find.byType(Scaffold).first)).state.uri.path;
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsOneWidget);
      expect(GoRouter.of(t.element(find.byType(Scaffold).first)).state.uri.path, antes, reason: 'no debe cambiar de pantalla');
      expect(find.text(pyme), findsOneWidget, reason: 'la pantalla en curso sigue debajo');
      expect(c.read(sesionProvider).rol, Rol.r04);

      await t.enterText(campoDeContrasena, 'contrasena');
      await t.tap(find.text('Continuar'));
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsNothing);
      expect(c.read(sesionProvider).estado, EstadoSesion.activa);
    });

    testWidgets('DT-50: una contraseña incorrecta NO reautentica: el diálogo sigue y la sesión sigue vencida', (t) async {
      final c = await montar(t, Rol.r04);
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();
      await t.enterText(campoDeContrasena, 'incorrecta');
      await t.tap(find.text('Continuar'));
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsOneWidget);
      expect(find.text('Contraseña incorrecta. Inténtalo de nuevo.'), findsOneWidget);
      expect(c.read(sesionProvider).estado, EstadoSesion.vencida);
    });

    testWidgets('posponer: se cierra el diálogo, queda el aviso y se puede reanudar', (t) async {
      final c = await montar(t, Rol.r04);
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();

      await t.tap(find.text('Cancelar'));
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsNothing);
      expect(find.text('Sesión vencida. Puedes leer, pero no guardar cambios.'), findsOneWidget);

      await t.tap(find.text('Reanudar sesión'));
      await t.pumpAndSettle();
      expect(find.text('Tu sesión venció'), findsOneWidget);
    });

    testWidgets('cerrar sesión desde el diálogo llama al servicio y sale al inicio de sesión', (t) async {
      final servicio = ServicioFalso();
      final c = await montar(t, Rol.r04, servicio: servicio);
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();

      await t.tap(find.text('Cerrar sesión'));
      await t.pumpAndSettle();
      expect(servicio.cierres, 1);
      expect(find.text('Inicio de sesión'), findsOneWidget);
    });

    testWidgets('DT-50: sin verificador la reautenticación falla cerrada, nunca acepta', (t) async {
      final c = ProviderContainer();
      addTearDown(c.dispose);
      c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'x', nombrePyme: 'y');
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
      await t.enterText(campoDeContrasena, 'cualquiera');
      await t.tap(find.text('Continuar'));
      await t.pumpAndSettle();
      expect(c.read(sesionProvider).estado, EstadoSesion.vencida);
    });

    testWidgets('DT-51: «Cerrar sesión» llama al servicio de cierre (servidor y almacén), no solo reinicia el estado', (t) async {
      final servicio = ServicioFalso();
      await montar(t, Rol.r04, servicio: servicio);
      await t.tap(find.byIcon(Icons.menu));
      await t.pumpAndSettle();
      await t.tap(find.text('Cerrar sesión'));
      await t.pumpAndSettle();
      // La salida definitiva se confirma en el diálogo: el servicio solo se llama al aceptar.
      await t.tap(find.descendant(of: find.byType(AlertDialog), matching: find.text('Cerrar sesión')).last);
      await t.pumpAndSettle();
      expect(servicio.cierres, 1);
    });

    testWidgets('el campo de contraseña de la reautenticación está oculto y tiene botón para mostrar (MASVS)', (t) async {
      final c = await montar(t, Rol.r04);
      c.read(sesionProvider.notifier).marcarVencida();
      await t.pumpAndSettle();
      expect(t.widget<TextField>(campoDeContrasena).obscureText, isTrue);
      await t.tap(find.byTooltip('Mostrar contraseña'));
      await t.pump();
      expect(t.widget<TextField>(campoDeContrasena).obscureText, isFalse);
    });

    testWidgets('sin conexión: aparece el banner y desaparece al reconectar', (t) async {
      final c = await montar(t, Rol.r04);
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
