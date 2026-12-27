import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../l10n/textos.dart';
import '../../funciones/paros/datos/repositorio_local_provider.dart';
import '../../funciones/inicio_sesion/datos/diagnostico.dart';
import '../../ui/atomos/atomos.dart';
import '../../ui/moleculas/dialogo_de_confirmacion.dart';
import '../datos/repositorio_api.dart';
import '../estados/estados.dart';
import '../sesion/autenticacion.dart';
import '../sesion/rol.dart';
import '../sesion/sesion.dart';
import '../tema/modo_de_tema.dart';
import '../tema/tokens.dart';
import 'destinos.dart';
import 'disposicion.dart';

/// Notificaciones sin leer (RF-12): el número lo decide el servidor; la UI solo lo muestra.
/// Los fallos no borran el último conteo conocido: no se inventa un 0 cuando la red falla.
class SinLeerNotifier extends Notifier<int> {
  @override
  int build() => 0;
  void fijar(int n) => state = n;

  Future<void> actualizar() async {
    try {
      state = await ref.read(repositorioApiProvider).notificacionesSinLeer();
    } catch (_) {
      // El banner de conexión y la bandeja ya explican el fallo; la campana conserva su último valor.
    }
  }
}

final notificacionesSinLeerProvider = NotifierProvider<SinLeerNotifier, int>(SinLeerNotifier.new);

String _titulo(Textos t, String ruta) {
  for (final d in Destino.values) {
    if (ruta.startsWith(d.ruta)) return d.etiqueta(t);
  }
  return t.nombreApp;
}

/// Pantallas de nivel superior: barra superior (☰, título, PYME, campana), barra inferior / riel / cajón permanente según el ancho
/// (DESIGN §3.4: <600 compacto, 600–839 mediano, ≥840 expandido).
class Cascaron extends ConsumerStatefulWidget {
  const Cascaron({super.key, required this.child});
  final Widget child;

  @override
  ConsumerState<Cascaron> createState() => _EstadoCascaron();
}

class _EstadoCascaron extends ConsumerState<Cascaron> {
  final _andamio = GlobalKey<ScaffoldState>();
  bool _cajonAbierto = false;

  @override
  void initState() {
    super.initState();
    final rol = ref.read(sesionProvider).rol;
    if (rol != null && tieneCampana(rol)) {
      ref.read(notificacionesSinLeerProvider.notifier).actualizar();
    }
  }

  @override
  Widget build(BuildContext context) {
    final sesion = ref.watch(sesionProvider);
    final rol = sesion.rol;
    // Al cerrar sesión el cascarón se reconstruye un instante antes de que el enrutador redirija a P1.
    if (rol == null) return const SizedBox.shrink();
    final t = Textos.of(context);
    final ruta = GoRouterState.of(context).uri.path;
    final destinos = destinosPorRol[rol]!;
    final secundarios = destinosSecundariosPorRol[rol]!;
    final indice = destinos.indexWhere((d) => ruta.startsWith(d.ruta));
    final tamano = MediaQuery.sizeOf(context);
    final ancho = tamano.width;
    final disposicion = Disposicion.de(tamano);
    final expandido = disposicion == Disposicion.expandida;
    final mediano = disposicion == Disposicion.mediana;
    final seleccion = indice < 0 ? null : indice;
    // En pantallas muy anchas el contenido se centra en vez de estirarse sin límite.
    final disponible = ancho - disposicion.anchoDeNavegacion;
    final relleno = disponible > 1200 ? (disponible - 1200) / 2 : 0.0;
    final sinLeer = ref.watch(notificacionesSinLeerProvider);

    final barra = AppBar(
      automaticallyImplyLeading: false,
      leading: expandido
          ? null
          : Builder(builder: (c) => IconButton(icon: const Icon(Icons.menu), tooltip: t.abrirMenu, onPressed: () => Scaffold.of(c).openDrawer())),
      titleSpacing: expandido ? Tokens.margenLateral : 0,
      title: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(_titulo(t, ruta), style: Theme.of(context).textTheme.titleLarge),
        Text(sesion.nombrePyme ?? '', style: Theme.of(context).textTheme.bodyMedium, maxLines: 1, overflow: TextOverflow.ellipsis),
      ]),
      actions: [
        if (tieneCampana(rol))
          IconButton(
            tooltip: t.notificacionesConConteo(sinLeer),
            onPressed: () => context.push('/notificaciones'),
            icon: Insignia(
              cantidad: sinLeer,
              etiqueta: t.notificacionesConConteo(sinLeer),
              child: const Icon(Icons.notifications_outlined),
            ),
          ),
      ],
    );

    final contenido = Column(children: [
      const BannerSinConexion(),
      Expanded(
        // Atrás cierra primero el cajón; desde otro destino vuelve al inicial; desde el inicial, Android
        // cierra la app (ADR 0066). Con `canPop: true` el sistema no consulta a la app, así que con el
        // cajón abierto tiene que ser `false` también en el inicial.
        child: PopScope(
          canPop: !_cajonAbierto && ruta == pantallaInicialPorRol[rol],
          onPopInvokedWithResult: (salio, _) {
            if (salio) return;
            if (_cajonAbierto) {
              _andamio.currentState?.closeDrawer();
            } else {
              context.go(pantallaInicialPorRol[rol]!);
            }
          },
          child: Padding(padding: EdgeInsets.symmetric(horizontal: relleno), child: widget.child),
        ),
      ),
    ]);

    Widget cuerpo = contenido;
    if (mediano) {
      cuerpo = Row(children: [
        if (destinos.isNotEmpty)
          NavigationRail(
            selectedIndex: seleccion,
            onDestinationSelected: (i) => context.go(destinos[i].ruta),
            labelType: NavigationRailLabelType.all,
            destinations: [for (final d in destinos) NavigationRailDestination(icon: Icon(d.icono), selectedIcon: Icon(d.iconoActivo), label: Text(d.etiqueta(t)))],
          ),
        Expanded(child: contenido),
      ]);
    } else if (expandido) {
      cuerpo = Row(children: [
        SizedBox(width: 360, child: _ContenidoDelCajon(destinos: [...destinos, ...secundarios], indice: indice)),
        Expanded(child: contenido),
      ]);
    }

    return Scaffold(
      key: _andamio,
      appBar: barra,
      // El cajón modal solo muestra los secundarios: los principales ya están en la barra o el riel (DESIGN §3.1).
      onDrawerChanged: (abierto) => setState(() => _cajonAbierto = abierto),
      drawer: expandido ? null : Drawer(width: _anchoDeCajon(ancho), child: _ContenidoDelCajon(destinos: secundarios, indice: -1)),
      body: SafeArea(child: cuerpo),
      // Con un solo destino (R-04) no hay barra inferior; los destinos principales no se repiten en el cajón (DESIGN §3.1).
      // En una ruta secundaria no se marca un destino falso: la barra no representa esa pantalla y el cajón sigue disponible.
      bottomNavigationBar: (!mediano && !expandido && destinos.length >= 2 && indice >= 0)
          ? MediaQuery.withClampedTextScaling(
              maxScaleFactor: _topeDeEtiquetas(context, [for (final d in destinos) d.etiquetaCompacta(t)]),
              child: Builder(builder: (context) => NavigationBar(
              selectedIndex: indice,
              // La altura por defecto (80) no crece con el texto del sistema: a x2 las
              // etiquetas se recortan. Se escala con techo para no comerse la pantalla.
              height: (80 * MediaQuery.textScalerOf(context).scale(1)).clamp(80.0, 168.0).toDouble(),
              onDestinationSelected: (i) => context.go(destinos[i].ruta),
              destinations: [for (final d in destinos) NavigationDestination(icon: Icon(d.icono), selectedIcon: Icon(d.iconoActivo), label: d.etiquetaCompacta(t))],
            )),
            )
          : null,
    );
  }
}

/// DT-134: las etiquetas de la barra crecen con el texto del sistema solo mientras quepan en una
/// línea (DESIGN §10); la pulsación larga muestra el nombre completo.
double _topeDeEtiquetas(BuildContext context, List<String> etiquetas) {
  final estilo = Theme.of(context).textTheme.labelMedium;
  var masAncha = 0.0;
  for (final etiqueta in etiquetas) {
    final medida = TextPainter(text: TextSpan(text: etiqueta, style: estilo), textDirection: TextDirection.ltr)..layout();
    if (medida.width > masAncha) masAncha = medida.width;
    medida.dispose();
  }
  final cabe = (MediaQuery.sizeOf(context).width / etiquetas.length - 2) / masAncha;
  return cabe < 1 ? 1 : cabe;
}

double _anchoDeCajon(double ancho) => ancho * 0.85 < 360 ? ancho * 0.85 : 360;

void _mostrarAyuda(BuildContext context, Textos t) => showDialog<void>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(t.ayuda),
        content: Text(t.ayudaTexto),
        actions: [TextButton(onPressed: () => Navigator.of(c).pop(), child: Text(t.cerrar))],
      ),
    );

void _mostrarAcercaDe(BuildContext context, Textos t) => showDialog<void>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(t.acercaDe),
        content: Consumer(
          builder: (_, ref, _) => Text(t.acercaDeTexto(ref.watch(infoDeLaAppProvider).value?.etiqueta ?? '…')),
        ),
        actions: [TextButton(onPressed: () => Navigator.of(c).pop(), child: Text(t.cerrar))],
      ),
    );

Future<void> _elegirTema(BuildContext context, WidgetRef ref, Textos t) async {
  final actual = ref.read(modoDeTemaProvider);
  final elegido = await showDialog<ThemeMode>(
    context: context,
    builder: (c) => AlertDialog(
      title: Text(t.apariencia),
      content: Column(mainAxisSize: MainAxisSize.min, children: [
        for (final (modo, etiqueta) in [
          (ThemeMode.system, t.temaSistema),
          (ThemeMode.light, t.temaClaro),
          (ThemeMode.dark, t.temaOscuro),
        ])
          ListTile(
            title: Text(etiqueta),
            trailing: actual == modo ? const Icon(Icons.check) : null,
            onTap: () => Navigator.of(c).pop(modo),
          ),
      ]),
      actions: [TextButton(onPressed: () => Navigator.of(c).pop(), child: Text(t.cancelar))],
    ),
  );
  if (elegido != null) ref.read(modoDeTemaProvider.notifier).cambiar(elegido);
}

Future<void> _confirmarCierre(BuildContext context, WidgetRef ref, Textos t) async {
  // Aviso antes de salir: los paros sin enviar se quedan en el teléfono, pero solo para esta cuenta.
  var pendientes = 0;
  try {
    final repo = await ref.read(repositorioLocalProvider.future);
    pendientes = repo == null ? 0 : await repo.contarPorEnviar();
  } catch (_) {
    // Si la base no responde, el aviso no bloquea el cierre de sesión.
  }
  if (!context.mounted) return;
  final confirmado = await mostrarConfirmacion(
    context,
    titulo: t.cerrarSesion,
    resumen: [t.cerrarSesionResumen, if (pendientes > 0) t.cerrarSesionConPendientes(pendientes)],
    consecuencia: t.cerrarSesionConsecuencia,
    confirmar: t.cerrarSesion,
    destructivo: true,
  );
  if (!confirmado) return;
  // La caché de solo lectura se va con la sesión; los paros se quedan para su dueño.
  await limpiarCachesLocales(ref);
  await ref.read(servicioDeAutenticacionProvider).cerrar();
}

class _ContenidoDelCajon extends ConsumerWidget {
  const _ContenidoDelCajon({required this.destinos, required this.indice});
  final List<Destino> destinos;
  final int indice;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final s = ref.watch(sesionProvider);
    if (s.rol == null) return const SizedBox.shrink();
    final esquema = Theme.of(context).colorScheme;
    final nombreRol = switch (s.rol!) { Rol.r04 => t.rolR04, Rol.r05 => t.rolR05 };

    Widget elemento(IconData i, String texto, VoidCallback f) =>
        ListTile(minTileHeight: 56, leading: Icon(i), title: Text(texto), onTap: f);

    // Al elegir un destino desde el cajón modal, ciérralo antes de navegar. En el cajón
    // permanente (pantallas expandidas) no hay ruta de Drawer que cerrar (DESIGN §3.1).
    void irA(String ruta) {
      final scaffold = Scaffold.maybeOf(context);
      if (scaffold?.isDrawerOpen ?? false) scaffold!.closeDrawer();
      context.go(ruta);
    }

    return Material(
      color: esquema.surfaceContainerLowest,
      child: SafeArea(
        child: SingleChildScrollView(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          // Cabecera: PYME, usuario y chip de rol (DESIGN §3.3, RF-02)
          Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(s.nombrePyme ?? '', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: Tokens.e1),
              Text(s.nombre ?? ''),
              const SizedBox(height: Tokens.e2),
              Chip(label: Text(nombreRol), backgroundColor: esquema.primaryContainer, labelStyle: TextStyle(color: esquema.onPrimaryContainer)),
            ]),
          ),
          const Divider(height: 1),
          for (var i = 0; i < destinos.length; i++)
            ListTile(
                minTileHeight: 56,
                selected: i == indice,
                leading: Icon(i == indice ? destinos[i].iconoActivo : destinos[i].icono),
                title: Text(destinos[i].etiqueta(t)),
                onTap: () => irA(destinos[i].ruta),
              ),
          elemento(Icons.info_outline, t.ayuda, () => _mostrarAyuda(context, t)),
          elemento(Icons.brightness_6_outlined, t.apariencia, () => _elegirTema(context, ref, t)),
          elemento(Icons.help_outline, t.acercaDe, () => _mostrarAcercaDe(context, t)),
          const SizedBox(height: Tokens.e4),
          const Divider(height: 1),
          elemento(Icons.password, t.cambiarContrasena, () {
            final scaffold = Scaffold.maybeOf(context);
            if (scaffold?.isDrawerOpen ?? false) scaffold!.closeDrawer();
            context.push(rutaDeClave);
          }),
          elemento(Icons.logout, t.cerrarSesion, () => _confirmarCierre(context, ref, t)),
        ]),
        ),
      ),
    );
  }
}
