import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

/// Respuesta JSON en UTF-8, como la envía Django (el constructor de `http` codifica en latin-1 si no se indica el juego de caracteres).
h.Response respuesta(String cuerpo, int estado, {Map<String, String> cabeceras = const {}}) =>
    h.Response.bytes(utf8.encode(cuerpo), estado, headers: {'content-type': 'application/json; charset=utf-8', ...cabeceras});

/// PL-22, PL-23, PL-24, DT-50, DT-51, RF-01, MASVS-AUTH: acceso, reautenticación y cierre de sesión contra el servidor (simulado).
class Servidor {
  Servidor({this.contrasena = 'correcta', this.rol = 'R-04', this.bloqueado = false, this.sinRed = false, this.tiempoAgotado = false, this.asistente});
  final bool? asistente;
  final String contrasena;
  final String rol;
  final bool bloqueado;
  bool sinRed;
  bool tiempoAgotado;
  final peticiones = <h.Request>[];
  final cuerpos = <Map<String, dynamic>>[];

  Future<h.Response> responder(h.Request p) async {
    if (sinRed) throw const SocketException('sin red');
    if (tiempoAgotado) throw TimeoutException('servidor frío');
    peticiones.add(p);
    final cuerpo = p.body.isEmpty ? <String, dynamic>{} : jsonDecode(p.body) as Map<String, dynamic>;
    cuerpos.add(cuerpo);
    switch (p.url.path) {
      case '/api/v1/auth/token/':
        if (bloqueado) return respuesta('{"detalle":"Demasiados intentos"}', 429, cabeceras: {'retry-after': '900'});
        if (cuerpo['password'] != contrasena) return respuesta('{"detalle":"Credenciales"}', 401);
        return respuesta('{"access":"acceso-${peticiones.length}","refresh":"refresco-${peticiones.length}"}', 200);
      case '/api/v1/auth/yo/':
        return respuesta(jsonEncode({'nombre': 'Laura Ríos', 'rol': rol, 'pyme': 'Metalmecánica del Bajío S.A. de C.V.', 'asistente_habilitado': ?asistente}), 200);
      case '/api/v1/auth/logout/':
        return respuesta('{}', 200);
    }
    return respuesta('{}', 404);
  }
}

class Banco {
  Banco(this.servidor) {
    c = ProviderContainer();
    cliente = ClienteApi(
      base: 'https://proxy:8443',
      tokens: almacen,
      alVencerSesion: () => c.read(sesionProvider.notifier).marcarVencida(),
      alCambiarConexion: (_) {},
      cliente: MockClient(servidor.responder),
    );
    servicio = ServicioDeAutenticacionHttp(api: cliente, tokens: almacen, leerSesion: () => c.read(sesionProvider), sesion: c.read(sesionProvider.notifier));
  }
  final Servidor servidor;
  final almacen = AlmacenEnMemoria();
  late final ProviderContainer c;
  late final ClienteApi cliente;
  late final ServicioDeAutenticacionHttp servicio;
  Sesion get sesion => c.read(sesionProvider);
}

void main() {
  late Banco b;
  Banco nuevo([Servidor? s]) {
    b = Banco(s ?? Servidor());
    addTearDown(b.c.dispose);
    return b;
  }

  for (final (valor, esperado) in [(true, true), (false, false), (null, false)]) {
    test('el perfil con asistente_habilitado=$valor deja el chat ${esperado ? 'ofrecido' : 'oculto'}', () async {
      nuevo(Servidor(asistente: valor));
      await b.servicio.iniciar('laura@empresa.mx', 'correcta');
      expect(b.sesion.asistenteHabilitado, esperado);
    });
  }

  group('Inicio de sesión (RF-01)', () {
    test('guarda los tokens, pide quién es y deja la sesión activa con su rol, nombre y PYME', () async {
      nuevo();
      await b.servicio.iniciar('laura@pyme.mx', 'correcta');
      expect(b.sesion.estado, EstadoSesion.activa);
      expect((b.sesion.rol, b.sesion.nombre, b.sesion.nombrePyme), (Rol.r04, 'Laura Ríos', 'Metalmecánica del Bajío S.A. de C.V.'));
      expect(await b.almacen.leerAcceso(), 'acceso-1');
      expect(await b.almacen.leerRefresco(), 'refresco-1');
      final yo = b.servidor.peticiones.last;
      expect(yo.url.path, '/api/v1/auth/yo/');
      expect(yo.headers['Authorization'], 'Bearer acceso-1');
      expect(yo.url.toString(), isNot(contains('acceso-1')));
    });

    test('contraseña incorrecta: CredencialesIncorrectas, sin tokens y sin sesión', () async {
      nuevo();
      await expectLater(b.servicio.iniciar('laura@pyme.mx', 'mala'), throwsA(isA<CredencialesIncorrectas>()));
      expect(b.sesion.estado, EstadoSesion.sinIniciar);
      expect(await b.almacen.leerAcceso(), isNull);
      expect(b.servidor.peticiones.where((p) => p.url.path == '/api/v1/auth/yo/'), isEmpty);
    });

    test('cuenta bloqueada (429): CuentaBloqueada, sin tokens y sin sesión', () async {
      nuevo(Servidor(bloqueado: true));
      await expectLater(b.servicio.iniciar('laura@pyme.mx', 'correcta'),
          throwsA(isA<CuentaBloqueada>().having((e) => e.espera, 'espera de Retry-After', const Duration(seconds: 900))));
      expect(b.sesion.estado, EstadoSesion.sinIniciar);
      expect(await b.almacen.leerAcceso(), isNull);
    });

    test('un rol que la app no conoce no inicia sesión y no deja tokens sueltos', () async {
      nuevo(Servidor(rol: 'R-99'));
      await expectLater(b.servicio.iniciar('laura@pyme.mx', 'correcta'), throwsA(isA<RespuestaInesperada>()));
      expect(b.sesion.estado, EstadoSesion.sinIniciar);
      expect(await b.almacen.leerAcceso(), isNull);
      expect(await b.almacen.leerRefresco(), isNull);
    });
  });

  group('Reautenticación (DT-50)', () {
    test('contraseña correcta: true, guarda tokens nuevos y la sesión sigue siendo la misma cuenta', () async {
      nuevo();
      await b.servicio.iniciar('laura@pyme.mx', 'correcta');
      expect(await b.servicio.reautenticar('correcta'), isTrue);
      final envio = b.servidor.cuerpos.last;
      expect(envio, {'email': 'laura@pyme.mx', 'password': 'correcta'});
      expect(await b.almacen.leerAcceso(), isNot('acceso-1'));
    });

    test('contraseña incorrecta: false y los tokens no cambian', () async {
      nuevo();
      await b.servicio.iniciar('laura@pyme.mx', 'correcta');
      expect(await b.servicio.reautenticar('mala'), isFalse);
      expect(await b.almacen.leerAcceso(), 'acceso-1');
    });

    test('sin correo en la sesión no se puede verificar: false, sin llamar al servidor', () async {
      nuevo();
      b.c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'x', nombrePyme: 'y');
      expect(await b.servicio.reautenticar('correcta'), isFalse);
      expect(b.servidor.peticiones, isEmpty);
    });

    test('cuenta bloqueada o sin red: false, nunca true', () async {
      nuevo(Servidor(bloqueado: true));
      b.c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'x', nombrePyme: 'y', correo: 'laura@pyme.mx');
      expect(await b.servicio.reautenticar('correcta'), isFalse);
      nuevo();
      b.c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'x', nombrePyme: 'y', correo: 'laura@pyme.mx');
      b.servidor.sinRed = true;
      expect(await b.servicio.reautenticar('correcta'), isFalse);
    });

    test('servidor que no responde o TLS no confiable: false, nunca true', () async {
      nuevo();
      b.c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'x', nombrePyme: 'y', correo: 'laura@pyme.mx');
      b.servidor.tiempoAgotado = true;
      expect(await b.servicio.reautenticar('correcta'), isFalse);
    });
  });

  group('Cierre de sesión (DT-51)', () {
    test('envía el refresh al servidor, borra los tokens y cierra la sesión', () async {
      nuevo();
      await b.servicio.iniciar('laura@pyme.mx', 'correcta');
      await b.servicio.cerrar();
      final cierre = b.servidor.peticiones.last;
      expect(cierre.url.path, '/api/v1/auth/logout/');
      expect(b.servidor.cuerpos.last, {'refresh': 'refresco-1'});
      expect(await b.almacen.leerAcceso(), isNull);
      expect(await b.almacen.leerRefresco(), isNull);
      expect(b.sesion.estado, EstadoSesion.sinIniciar);
    });

    test('sin red igual borra lo local y cierra la sesión', () async {
      nuevo();
      await b.servicio.iniciar('laura@pyme.mx', 'correcta');
      b.servidor.sinRed = true;
      await b.servicio.cerrar();
      expect(await b.almacen.leerAcceso(), isNull);
      expect(await b.almacen.leerRefresco(), isNull);
      expect(b.sesion.estado, EstadoSesion.sinIniciar);
    });

    test('un 401 del cierre (refresh ya usado) no se toma por sesión vencida', () async {
      final s = Servidor();
      final casiTodo = Banco(s);
      addTearDown(casiTodo.c.dispose);
      await casiTodo.almacen.guardar(acceso: 'a', refresco: 'r');
      casiTodo.c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'x', nombrePyme: 'y');
      final c = ClienteApi(
        base: 'https://proxy:8443',
        tokens: casiTodo.almacen,
        alVencerSesion: () => casiTodo.c.read(sesionProvider.notifier).marcarVencida(),
        alCambiarConexion: (_) {},
        cliente: MockClient((_) async => respuesta('{"detalle":"Token inválido"}', 401)),
      );
      await expectLater(c.post('/api/v1/auth/logout/', {'refresh': 'r'}), throwsA(isA<ErrorDelServidor>()));
      expect(casiTodo.c.read(sesionProvider).estado, EstadoSesion.activa);
    });
  });
}
