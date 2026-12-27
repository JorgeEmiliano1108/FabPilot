import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../funciones/alerta/presentacion/pantalla_alerta.dart';
import '../../funciones/bitacora/presentacion/pantalla_bitacora.dart';
import '../../funciones/buzon/presentacion/pantalla_buzon.dart';
import '../../funciones/componentes/presentacion/pantalla_componentes.dart';
import '../../funciones/hoy/presentacion/pantalla_hoy.dart';
import '../../funciones/historial/presentacion/pantalla_historial.dart';
import '../../funciones/informe/presentacion/pantalla_informe.dart';
import '../../funciones/inicio_sesion/presentacion/pantalla_cambiar_contrasena.dart';
import '../../funciones/inicio_sesion/presentacion/pantalla_inicio_sesion.dart';
import '../../funciones/mantenimiento/presentacion/pantalla_mantenimiento.dart';
import '../../funciones/mantenimiento/presentacion/pantalla_plan_de_mantenimiento.dart';
import '../../funciones/maquinas/presentacion/pantalla_hub_maquina.dart';
import '../../funciones/maquinas/presentacion/pantalla_maquinas.dart';
import '../../funciones/notificaciones/presentacion/pantalla_notificaciones.dart';
import '../../funciones/panel/presentacion/pantalla_panel.dart';
import '../../funciones/paros/presentacion/pantalla_paros.dart';
import '../../funciones/paros/presentacion/pantalla_registrar_paro.dart';
import '../../funciones/tablero/presentacion/pantalla_tablero.dart';
import '../../l10n/textos.dart';
import '../../ui/plantillas/plantillas.dart';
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
        // Edge-to-edge: el contenido no queda bajo la barra de gestos (la barra superior cubre la de estado).
        body: SafeArea(top: false, child: cuerpo),
      );

  return GoRouter(
    initialLocation: '/inicio-sesion',
    refreshListenable: refresco,
    redirect: (contexto, estado) {
      final s = ref.read(sesionProvider);
      final ruta = estado.uri.path;
      if (!s.autenticada) return ruta == '/inicio-sesion' ? null : '/inicio-sesion';
      if (s.debeCambiarClave) return ruta == rutaDeClave ? null : rutaDeClave;
      if (ruta == '/inicio-sesion') return pantallaInicialPorRol[s.rol!];
      if (ruta == rutaDeClave) return null; // cada cuenta cambia la suya
      return rutaPermitida(s.rol!, ruta) ? null : pantallaInicialPorRol[s.rol!];
    },
    routes: [
      GoRoute(path: '/inicio-sesion', builder: (_, _) => const Scaffold(body: SafeArea(child: PantallaInicioSesion()))),
      GoRoute(path: '/sin-acceso', builder: (_, _) => const Scaffold(body: Center(child: Text('Tu cuenta no usa esta app.')))),
      GoRoute(path: rutaDeClave, builder: (c, _) => const PantallaCambiarContrasena()),
      ShellRoute(
        builder: (_, _, hijo) => Cascaron(child: hijo),
        routes: [
          GoRoute(path: '/hoy', builder: (_, _) => const PantallaHoy()),
          GoRoute(path: '/maquinas', builder: (_, _) => const PantallaMaquinas()),
          GoRoute(path: '/paros', builder: (_, _) => const AnchoDeLectura(child: PantallaParos())),
          GoRoute(path: '/mantenimiento', builder: (_, _) => const AnchoDeLectura(child: PantallaMantenimiento())),
          GoRoute(path: '/componentes', builder: (_, _) => const AnchoDeLectura(child: PantallaComponentes())),
          GoRoute(path: '/bitacora', builder: (_, _) => const AnchoDeLectura(child: PantallaBitacora())),
          GoRoute(path: '/panel', builder: (_, _) => const PantallaPanel()),
          GoRoute(path: '/tablero', builder: (_, _) => const AnchoDeLectura(child: PantallaTablero())),
          GoRoute(path: '/buzon', builder: (_, _) => const AnchoDeLectura(child: PantallaBuzon())),
        ],
      ),
      // Pantallas de detalle: flecha atrás, sin barra inferior (DESIGN §3.1)
      // Hub de la Máquina (Dirección B): /maquinas/:id y sus secciones.
      GoRoute(
        path: '/maquinas/:maquinaId',
        builder: (c, _) => detalle(c, const PantallaHubMaquina(), Textos.of(c).tituloMaquinas),
        routes: [
          GoRoute(path: ':seccion', builder: (c, _) => detalle(c, const PantallaHubMaquina(), Textos.of(c).tituloMaquinas)),
        ],
      ),
      GoRoute(path: '/historial', builder: (c, e) => detalle(c, AnchoDeLectura(child: PantallaHistorial(
              maquinaId: int.tryParse(e.uri.queryParameters['maquina'] ?? ''))), Textos.of(c).tituloHistorial)),
      GoRoute(path: '/informe', builder: (c, e) => detalle(c, AnchoDeLectura(child: PantallaInforme(
              maquinaId: int.tryParse(e.uri.queryParameters['maquina'] ?? ''))), Textos.of(c).tituloInforme)),
      GoRoute(path: '/paros/nuevo', builder: (c, e) => detalle(c, AnchoDeLectura(child: PantallaRegistrarParo(
              maquinaId: int.tryParse(e.uri.queryParameters['maquina'] ?? ''),
              planificado: e.uri.queryParameters['tipo'] == 'planificado')), Textos.of(c).nuevoParo)),
      GoRoute(path: '/alertas/:alertaId', builder: (c, e) => detalle(c, const PantallaAlerta(), Textos.of(c).tituloAlerta)),
      GoRoute(path: '/plan-mantenimiento/:maquinaId',
          builder: (c, e) => detalle(c, const AnchoDeLectura(child: PantallaPlanDeMantenimiento()), Textos.of(c).planDeMantenimiento)),
      GoRoute(path: '/notificaciones', builder: (c, _) => detalle(c, const AnchoDeLectura(child: PantallaNotificaciones()), Textos.of(c).tituloNotificaciones)),
    ],
  );
});
