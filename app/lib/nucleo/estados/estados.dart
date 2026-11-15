import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../l10n/textos.dart';
import '../red/cliente_api.dart';
import '../sesion/sesion.dart';
import '../tema/tokens.dart';

/// Estados globales de toda pantalla (DESIGN §7): un widget por estado, reutilizado en todas.
class EstadoCargando extends StatelessWidget {
  const EstadoCargando({super.key, this.bloques = 3});
  final int bloques;

  @override
  Widget build(BuildContext context) {
    final color = Theme.of(context).colorScheme.outline.withValues(alpha: 0.2);
    return Semantics(
      label: Textos.of(context).estadoCargando,
      liveRegion: true,
      child: ExcludeSemantics(
        child: ListView(padding: const EdgeInsets.all(Tokens.margenLateral), physics: const NeverScrollableScrollPhysics(), children: [
          for (var i = 0; i < bloques; i++)
            Container(height: 96, margin: const EdgeInsets.only(bottom: Tokens.e3), decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta))),
        ]),
      ),
    );
  }
}

class EstadoVacio extends StatelessWidget {
  const EstadoVacio({super.key, required this.icono, required this.mensaje, this.etiquetaAccion, this.alAccionar});
  final IconData icono;
  final String mensaje;
  final String? etiquetaAccion;
  final VoidCallback? alAccionar;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(Tokens.e6),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(icono, size: 48, color: Theme.of(context).colorScheme.onSurfaceVariant),
            const SizedBox(height: Tokens.e4),
            Text(mensaje, textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyLarge),
            if (etiquetaAccion != null) ...[
              const SizedBox(height: Tokens.e4),
              OutlinedButton(onPressed: alAccionar, child: Text(etiquetaAccion!)),
            ],
          ]),
        ),
      );
}

/// Error en lenguaje humano: qué pasó y cómo seguir. Nunca códigos como 403 o 500.
class EstadoError extends StatelessWidget {
  const EstadoError({super.key, this.titulo, this.cuerpo, required this.alReintentar});
  final String? titulo, cuerpo;
  final VoidCallback alReintentar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Semantics(
      liveRegion: true,
      child: EstadoVacio(icono: Icons.error_outline, mensaje: '${titulo ?? t.estadoErrorTitulo}\n${cuerpo ?? t.estadoErrorCuerpo}', etiquetaAccion: t.reintentar, alAccionar: alReintentar),
    );
  }
}

/// Franja bajo la barra superior: «Sin conexión» (DESIGN §5). No aparece si hay conexión.
class BannerSinConexion extends ConsumerWidget {
  const BannerSinConexion({super.key, this.mensaje});
  final String? mensaje;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (ref.watch(conexionProvider)) return const SizedBox.shrink();
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    return Semantics(
      liveRegion: true,
      child: Container(
        width: double.infinity,
        color: esquema.primaryContainer,
        padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral, vertical: Tokens.e3),
        child: Row(children: [
          Icon(Icons.cloud_off, color: esquema.onPrimaryContainer),
          const SizedBox(width: Tokens.e3),
          Expanded(child: Text(mensaje ?? t.bannerSinConexion, style: TextStyle(color: esquema.onPrimaryContainer))),
        ]),
      ),
    );
  }
}

/// Diálogo de reautenticación SOBRE la pantalla en curso (RF-01): no navega, así no se pierde lo capturado.
class CapaDeSesionVencida extends ConsumerWidget {
  const CapaDeSesionVencida({super.key, required this.child, this.alReautenticar});
  final Widget child;
  final Future<bool> Function(String contrasena)? alReautenticar;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final vencida = ref.watch(sesionProvider).estado == EstadoSesion.vencida;
    return Stack(children: [
      child,
      // El `builder` de MaterialApp queda por encima del Navigator: el diálogo trae su propio Overlay (tooltips, selección de texto).
      if (vencida)
        Positioned.fill(
          child: Overlay(initialEntries: [OverlayEntry(builder: (_) => _DialogoReautenticacion(alReautenticar: alReautenticar))]),
        ),
    ]);
  }
}

class _DialogoReautenticacion extends ConsumerStatefulWidget {
  const _DialogoReautenticacion({this.alReautenticar});
  final Future<bool> Function(String contrasena)? alReautenticar;
  @override
  ConsumerState<_DialogoReautenticacion> createState() => _EstadoDialogo();
}

class _EstadoDialogo extends ConsumerState<_DialogoReautenticacion> {
  final _c = TextEditingController();
  bool _ver = false;
  bool _rechazada = false;
  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  Future<void> _continuar() async {
    // DT-50: sin verificador o ante cualquier fallo la reautenticación NO procede (falla cerrada).
    var ok = false;
    try {
      ok = await (widget.alReautenticar?.call(_c.text) ?? Future.value(false));
    } catch (_) {
      ok = false;
    }
    if (!mounted) return;
    if (ok) {
      ref.read(sesionProvider.notifier).reautenticada();
    } else {
      setState(() => _rechazada = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Stack(children: [
      ModalBarrier(color: Theme.of(context).colorScheme.scrim.withValues(alpha: 0.54), dismissible: false),
      Center(
        child: Semantics(
          scopesRoute: true,
          explicitChildNodes: true,
          label: t.sesionVencidaTitulo,
          child: Material(
            borderRadius: BorderRadius.circular(Tokens.rRadioDialogo),
            color: Theme.of(context).colorScheme.surfaceContainerLowest,
            child: Padding(
              padding: const EdgeInsets.all(Tokens.e6),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 360),
                child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(t.sesionVencidaTitulo, style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: Tokens.e3),
                  Text(t.sesionVencidaCuerpo),
                  const SizedBox(height: Tokens.e4),
                  TextField(
                    controller: _c,
                    obscureText: !_ver,
                    decoration: InputDecoration(
                      labelText: t.contrasena,
                      errorText: _rechazada ? 'Contraseña incorrecta. Inténtalo de nuevo.' : null,
                      suffixIcon: IconButton(icon: Icon(_ver ? Icons.visibility_off : Icons.visibility), tooltip: _ver ? 'Ocultar contraseña' : 'Mostrar contraseña', onPressed: () => setState(() => _ver = !_ver)),
                    ),
                  ),
                  const SizedBox(height: Tokens.e4),
                  Align(alignment: Alignment.centerRight, child: FilledButton(onPressed: _continuar, child: Text(t.continuar))),
                ]),
              ),
            ),
          ),
        ),
      ),
    ]);
  }
}
