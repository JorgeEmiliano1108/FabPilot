import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../l10n/textos.dart';
import '../red/cliente_api.dart';
import '../sesion/sesion.dart';
import '../../ui/atomos/atomos.dart';
import '../../ui/moleculas/moleculas.dart';
import '../tema/tokens.dart';

/// Conectores de estado global (DESIGN §7) que necesitan Riverpod. Lo visual vive en `ui/` (ADR 0022): aquí solo se decide QUÉ mostrar.
/// Franja bajo la barra superior: «Sin conexión» (DESIGN §5). No aparece si hay conexión.
class BannerSinConexion extends ConsumerWidget {
  const BannerSinConexion({super.key, this.mensaje});
  final String? mensaje;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (ref.watch(conexionProvider)) return const SizedBox.shrink();
    return BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: mensaje ?? Textos.of(context).bannerSinConexion);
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
                  CampoDeTexto(etiqueta: t.contrasena, controlador: _c, oculto: true, error: _rechazada ? 'Contraseña incorrecta. Inténtalo de nuevo.' : null),
                  const SizedBox(height: Tokens.e4),
                  Align(alignment: Alignment.centerRight, child: BotonPrincipal(texto: t.continuar, alPulsar: _continuar)),
                ]),
              ),
            ),
          ),
        ),
      ),
    ]);
  }
}
