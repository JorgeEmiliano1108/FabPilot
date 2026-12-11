import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../l10n/textos.dart';
import '../../funciones/paros/datos/repositorio_local_provider.dart';
import '../red/cliente_api.dart';
import '../sesion/autenticacion.dart';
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
/// Ofrece tres salidas: continuar, posponer (modo lectura con aviso) y cerrar sesión. Nunca atrapa al usuario.
class CapaDeSesionVencida extends ConsumerStatefulWidget {
  const CapaDeSesionVencida({super.key, required this.child, this.alReautenticar});
  final Widget child;
  final Future<bool> Function(String contrasena)? alReautenticar;

  @override
  ConsumerState<CapaDeSesionVencida> createState() => _EstadoCapaDeSesion();
}

class _EstadoCapaDeSesion extends ConsumerState<CapaDeSesionVencida> {
  bool _pospuesta = false;

  @override
  Widget build(BuildContext context) {
    final vencida = ref.watch(sesionProvider).estado == EstadoSesion.vencida;
    ref.listen(sesionProvider, (_, siguiente) {
      if (siguiente.estado != EstadoSesion.vencida && _pospuesta) {
        setState(() => _pospuesta = false);
      }
    });
    return Stack(children: [
      widget.child,
      // El `builder` de MaterialApp queda por encima del Navigator: el diálogo trae su propio Overlay (tooltips, selección de texto).
      if (vencida && !_pospuesta)
        Positioned.fill(
          child: Overlay(
            initialEntries: [
              OverlayEntry(
                builder: (_) => _DialogoReautenticacion(
                  alReautenticar: widget.alReautenticar,
                  alPosponer: () => setState(() => _pospuesta = true),
                ),
              ),
            ],
          ),
        ),
      if (vencida && _pospuesta)
        Positioned(top: 0, left: 0, right: 0, child: _AvisoDeSesionVencida(alReanudar: () => setState(() => _pospuesta = false))),
    ]);
  }
}

/// Tras posponer: la app queda en modo lectura y el aviso permite reanudar o cerrar sesión.
class _AvisoDeSesionVencida extends StatelessWidget {
  const _AvisoDeSesionVencida({required this.alReanudar});
  final VoidCallback alReanudar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    return Material(
      color: esquema.errorContainer,
      child: SafeArea(
        bottom: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(Tokens.e4, Tokens.e2, Tokens.e2, Tokens.e2),
          child: Row(children: [
            Icon(Icons.lock_clock, color: esquema.onErrorContainer),
            const SizedBox(width: Tokens.e2),
            Expanded(
              child: Text(t.sesionVencidaBanner,
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: esquema.onErrorContainer)),
            ),
            TextButton(
              style: TextButton.styleFrom(foregroundColor: esquema.onErrorContainer),
              onPressed: alReanudar,
              child: Text(t.reanudarSesion),
            ),
          ]),
        ),
      ),
    );
  }
}

class _DialogoReautenticacion extends ConsumerStatefulWidget {
  const _DialogoReautenticacion({this.alReautenticar, this.alPosponer});
  final Future<bool> Function(String contrasena)? alReautenticar;
  final VoidCallback? alPosponer;
  @override
  ConsumerState<_DialogoReautenticacion> createState() => _EstadoDialogo();
}

class _EstadoDialogo extends ConsumerState<_DialogoReautenticacion> {
  final _c = TextEditingController();
  bool _rechazada = false;
  bool _enviando = false;

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  Future<void> _continuar() async {
    if (_enviando) return;
    setState(() => _enviando = true);
    // DT-50: sin verificador o ante cualquier fallo la reautenticación NO procede (falla cerrada).
    var ok = false;
    try {
      ok = await (widget.alReautenticar?.call(_c.text) ?? Future.value(false));
    } catch (_) {
      ok = false;
    }
    if (!mounted) return;
    setState(() => _enviando = false);
    if (ok) {
      ref.read(sesionProvider.notifier).reautenticada();
    } else {
      setState(() => _rechazada = true);
    }
  }

  Future<void> _cerrarSesion() async {
    await limpiarCachesLocales(ref);
    await ref.read(servicioDeAutenticacionProvider).cerrar();
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Stack(children: [
      ModalBarrier(color: Theme.of(context).colorScheme.scrim.withValues(alpha: 0.54), dismissible: false),
      Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(Tokens.e4),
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
                  child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                    Text(t.sesionVencidaTitulo, style: Theme.of(context).textTheme.titleLarge),
                    const SizedBox(height: Tokens.e3),
                    Text(t.sesionVencidaCuerpo),
                    const SizedBox(height: Tokens.e4),
                    CampoDeTexto(
                      etiqueta: t.contrasena,
                      controlador: _c,
                      oculto: true,
                      error: _rechazada ? t.contrasenaIncorrecta : null,
                    ),
                    const SizedBox(height: Tokens.e4),
                    BotonPrincipal(
                      texto: t.continuar,
                      planta: true,
                      cargando: _enviando,
                      alPulsar: _continuar,
                    ),
                    const SizedBox(height: Tokens.e2),
                    BotonSecundario(
                      texto: t.cancelar,
                      planta: true,
                      alPulsar: widget.alPosponer,
                    ),
                    const SizedBox(height: Tokens.e2),
                    const Divider(),
                    TextButton(onPressed: _cerrarSesion, child: Text(t.cerrarSesion)),
                  ]),
                ),
              ),
            ),
          ),
        ),
      ),
    ]);
  }
}
