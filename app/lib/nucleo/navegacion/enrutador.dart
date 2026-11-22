import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../funciones/alerta/presentacion/pantalla_alerta.dart';
import '../../funciones/borradores/presentacion/pantalla_borrador.dart';
import '../../funciones/borradores/presentacion/pantalla_borradores.dart';
import '../../funciones/inicio_sesion/presentacion/pantalla_inicio_sesion.dart';
import '../../funciones/maquinas/presentacion/pantalla_maquinas.dart';
import '../../funciones/notificaciones/presentacion/pantalla_notificaciones.dart';
import '../../funciones/paros/presentacion/pantalla_paros.dart';
import '../../funciones/tablero/presentacion/pantalla_tablero.dart';
import '../../l10n/textos.dart';
import '../sesion/sesion.dart';
import 'cascaron.dart';
import 'destinos.dart';

/// Rutas con guarda por rol. La guarda solo OCULTA; Django vuelve a decidir en cada petición (RNF-03, MASVS-AUTH).
/// Una sesión VENCIDA no redirige: la pantalla en curso se conserva bajo el diálogo de reautenticación (RF-01).
final enrutadorProvider = Provider<GoRouter>((ref) {
  final refresco = ValueNotifier<int>(0);
  ref.listen(sesionProvider, (_, _) => refresco.value++);
  ref.onDispose(refresco.dispose);

  Widget detalle(BuildContext c, Widget cuerpo, String titulo) => Scaffold(
        appBar: AppBar(leading: BackButton(onPressed: () => c.pop()), title: Text(titulo)),
        body: cuerpo,
      );

  return GoRouter(
    initialLocation: '/inicio-sesion',
    refreshListenable: refresco,
    redirect: (contexto, estado) {
      final s = ref.read(sesionProvider);
      final ruta = estado.uri.path;
      if (!s.autenticada) return ruta == '/inicio-sesion' ? null : '/inicio-sesion';
      if (ruta == '/inicio-sesion') return pantallaInicialPorRol[s.rol!];
      return rutaPermitida(s.rol!, ruta) ? null : pantallaInicialPorRol[s.rol!];
    },
    routes: [
      GoRoute(path: '/inicio-sesion', builder: (_, _) => const Scaffold(body: SafeArea(child: PantallaInicioSesion()))),
      GoRoute(path: '/sin-acceso', builder: (_, _) => const Scaffold(body: Center(child: Text('Tu cuenta no usa esta app.')))),
      ShellRoute(
        builder: (_, _, hijo) => Cascaron(child: hijo),
        routes: [
          GoRoute(path: '/maquinas', builder: (_, _) => const PantallaMaquinas()),
          GoRoute(path: '/paros', builder: (_, _) => const PantallaParos()),
          GoRoute(path: '/borradores', builder: (_, _) => const PantallaBorradores()),
          GoRoute(path: '/tablero', builder: (_, _) => const PantallaTablero()),
        ],
      ),
      // Pantallas de detalle: flecha atrás, sin barra inferior (DESIGN §3.1)
      GoRoute(path: '/alerta/:alertaId', builder: (c, e) => detalle(c, PantallaAlerta(alertaId: int.tryParse(e.pathParameters['alertaId'] ?? '') ?? -1), Textos.of(c).tituloAlerta)),
      GoRoute(path: '/borradores/:borradorId', builder: (c, e) => detalle(c, PantallaBorrador(borradorId: int.tryParse(e.pathParameters['borradorId'] ?? '') ?? -1), Textos.of(c).tituloBorradores)),
      GoRoute(path: '/notificaciones', builder: (c, _) => detalle(c, const PantallaNotificaciones(), Textos.of(c).tituloNotificaciones)),
    ],
  );
});
