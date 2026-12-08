import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../asistente/presentacion/hoja_de_chat.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../nucleo/navegacion/cascaron.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';

final notificacionesProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).notificaciones());

/// RF-12: bandeja de notificaciones de la PYME. Los cinco estados los pinta la plantilla;
/// la pantalla solo decide qué caso mostrar y qué hacer al marcar como leída.
class PantallaNotificaciones extends ConsumerStatefulWidget {
  const PantallaNotificaciones({super.key});

  @override
  ConsumerState<PantallaNotificaciones> createState() => _EstadoNotificaciones();
}

class _EstadoNotificaciones extends ConsumerState<PantallaNotificaciones> {
  int? _marcando;
  bool _marcandoTodas = false;

  @override
  void initState() {
    super.initState();
    // Entrar a la bandeja refresca tanto la lista como el conteo de la campana.
    ref.invalidate(notificacionesProvider);
    ref.read(notificacionesSinLeerProvider.notifier).actualizar();
  }

  Future<void> _marcar(Notificacion n) async {
    final t = Textos.of(context);
    final contexto = context;
    setState(() => _marcando = n.id);
    try {
      await ref.read(repositorioApiProvider).marcarNotificacionLeida(n.id);
      if (!mounted) return;
      ref.invalidate(notificacionesProvider);
      await ref.read(notificacionesSinLeerProvider.notifier).actualizar();
    } catch (e) {
      if (contexto.mounted) {
        final detalle = e is ErrorDelServidor && e.detalle.isNotEmpty ? e.detalle : t.errorGuardar;
        ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(detalle)));
      }
    } finally {
      if (mounted) setState(() => _marcando = null);
    }
  }

  Future<void> _marcarTodas() async {
    final t = Textos.of(context);
    final contexto = context;
    setState(() => _marcandoTodas = true);
    try {
      await ref.read(repositorioApiProvider).marcarTodasNotificacionesLeidas();
      if (!mounted) return;
      ref.invalidate(notificacionesProvider);
      await ref.read(notificacionesSinLeerProvider.notifier).actualizar();
    } catch (e) {
      if (contexto.mounted) {
        final detalle = e is ErrorDelServidor && e.detalle.isNotEmpty ? e.detalle : t.errorGuardar;
        ScaffoldMessenger.of(contexto).showSnackBar(SnackBar(content: Text(detalle)));
      }
    } finally {
      if (mounted) setState(() => _marcandoTodas = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final estado = estadoDesdeAsync(ref.watch(notificacionesProvider));
    final hayNoLeidas = switch (estado) {
      ConDatos(:final datos) => datos.any((n) => !n.leida),
      _ => false,
    };
    return ListaPerezosa<Notificacion>(
      estado: estado,
      mensajeVacio: t.sinNotificaciones,
      iconoVacio: Icons.notifications_none_outlined,
      alReintentar: () => ref.invalidate(notificacionesProvider),
      padding: const EdgeInsets.all(Tokens.margenLateral),
      encabezado: [
        if (hayNoLeidas)
          Align(
            alignment: Alignment.centerRight,
            child: TextButton.icon(
              onPressed: _marcando == null && !_marcandoTodas ? _marcarTodas : null,
              icon: const Icon(Icons.done_all),
              label: Text(t.marcarTodas),
            ),
          ),
      ],
      itemBuilder: (context, n) => TarjetaDeNotificacion(
        notificacion: n,
        alMarcar: _marcando == null ? () => _marcar(n) : null,
        alVerPlan: n.contextoTipo == 'mantenimiento' && n.contextoMaquinaId != null
            ? () => context.push('/plan-mantenimiento/${n.contextoMaquinaId}')
            : null,
        alVerAlerta: n.contextoTipo == 'alerta' && n.contextoMaquinaId != null
            ? () => context.push('/alertas/${n.contextoAlertaId}')
            : null,
        alPreguntar: () {
          final tipo = n.contextoTipo;
          final id = tipo == 'alerta' ? n.contextoAlertaId : n.contextoMaquinaId;
          if (id != null) {
            mostrarHojaDeChat(context, ref, contextoTipo: tipo, contextoId: id);
          }
        },
      ),
    );
  }
}
