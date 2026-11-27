import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../l10n/textos.dart';
import '../datos/repositorio_api.dart';
import '../estados/estados.dart';
import '../sesion/autenticacion.dart';
import '../sesion/rol.dart';
import '../sesion/sesion.dart';
import '../tema/tokens.dart';
import 'destinos.dart';

/// Cuántos paros esperan envío (RF-13). Lo reemplaza la base local en el Sprint de HU-13.
class PendientesNotifier extends Notifier<int> {
  @override
  int build() => 0;
  void fijar(int n) => state = n;
}

final pendientesDeEnvioProvider = NotifierProvider<PendientesNotifier, int>(PendientesNotifier.new);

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
    final indice = destinos.indexWhere((d) => ruta.startsWith(d.ruta));
    final ancho = MediaQuery.sizeOf(context).width;
    final expandido = ancho >= 840, mediano = ancho >= 600 && !expandido;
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
            icon: Badge(isLabelVisible: sinLeer > 0, label: Text('$sinLeer'), child: const Icon(Icons.notifications_outlined)),
          ),
      ],
    );

    final contenido = Column(children: [const BannerSinConexion(), Expanded(child: widget.child)]);

    Widget cuerpo = contenido;
    if (mediano) {
      cuerpo = Row(children: [
        if (destinos.isNotEmpty)
          NavigationRail(
            selectedIndex: indice < 0 ? 0 : indice,
            onDestinationSelected: (i) => context.go(destinos[i].ruta),
            labelType: NavigationRailLabelType.all,
            destinations: [for (final d in destinos) NavigationRailDestination(icon: Icon(d.icono), selectedIcon: Icon(d.iconoActivo), label: Text(d.etiqueta(t)))],
          ),
        Expanded(child: contenido),
      ]);
    } else if (expandido) {
      cuerpo = Row(children: [SizedBox(width: 360, child: _ContenidoDelCajon(destinos: destinos, indice: indice, permanente: true)), Expanded(child: contenido)]);
    }

    return Scaffold(
      appBar: barra,
      drawer: expandido ? null : Drawer(width: _anchoDeCajon(ancho), child: const _ContenidoDelCajon(destinos: [], indice: -1)),
      body: SafeArea(child: cuerpo),
      // Con un solo destino (R-04) no hay barra inferior; los destinos principales no se repiten en el cajón (DESIGN §3.1).
      bottomNavigationBar: (!mediano && !expandido && destinos.length >= 2)
          ? NavigationBar(
              selectedIndex: indice < 0 ? 0 : indice,
              onDestinationSelected: (i) => context.go(destinos[i].ruta),
              destinations: [for (final d in destinos) NavigationDestination(icon: Icon(d.icono), selectedIcon: Icon(d.iconoActivo), label: d.etiqueta(t))],
            )
          : null,
    );
  }
}

double _anchoDeCajon(double ancho) => ancho * 0.85 < 360 ? ancho * 0.85 : 360;

class _ContenidoDelCajon extends ConsumerWidget {
  const _ContenidoDelCajon({required this.destinos, required this.indice, this.permanente = false});
  final List<Destino> destinos;
  final int indice;
  final bool permanente;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final s = ref.watch(sesionProvider);
    if (s.rol == null) return const SizedBox.shrink();
    final esquema = Theme.of(context).colorScheme;
    final pendientes = ref.watch(pendientesDeEnvioProvider);
    final nombreRol = switch (s.rol!) { Rol.r01 => t.rolR01, Rol.r02 => t.rolR02, Rol.r03 => t.rolR03, Rol.r04 => t.rolR04, Rol.r05 => t.rolR05 };

    Widget elemento(IconData i, String texto, VoidCallback f) =>
        ListTile(minTileHeight: 56, leading: Icon(i), title: Text(texto), onTap: f);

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
          if (permanente)
            for (var i = 0; i < destinos.length; i++)
              ListTile(
                minTileHeight: 56,
                selected: i == indice,
                leading: Icon(i == indice ? destinos[i].iconoActivo : destinos[i].icono),
                title: Text(destinos[i].etiqueta(t)),
                onTap: () => context.go(destinos[i].ruta),
              ),
          // Solo R-04 en Android (RF-13 [propuesto]); en web no hay datos locales (D-09).
          if (s.rol == Rol.r04 && !kIsWeb) elemento(Icons.schedule, t.pendientesDeEnviar(pendientes), () => context.go('/paros')),
          elemento(Icons.info_outline, t.ayuda, () {}),
          elemento(Icons.brightness_6_outlined, t.apariencia, () {}),
          elemento(Icons.help_outline, t.acercaDe, () {}),
          const SizedBox(height: Tokens.e4),
          const Divider(height: 1),
          elemento(Icons.logout, t.cerrarSesion, () => ref.read(servicioDeAutenticacionProvider).cerrar()),
        ]),
        ),
      ),
    );
  }
}
