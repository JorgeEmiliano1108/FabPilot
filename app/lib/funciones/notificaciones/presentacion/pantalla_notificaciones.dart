import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../asistente/presentacion/hoja_de_chat.dart';
import '../../../nucleo/estados/async.dart';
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

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return PlantillaDeLista(
      estado: estadoDesdeAsync(ref.watch(notificacionesProvider)),
      mensajeVacio: t.sinNotificaciones,
      iconoVacio: Icons.notifications_none_outlined,
      alReintentar: () => ref.invalidate(notificacionesProvider),
      constructor: (notificaciones) => Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: Column(children: [
          for (final n in notificaciones)
            Padding(
              padding: const EdgeInsets.only(bottom: Tokens.e3),
              child: TarjetaDeNotificacion(
                notificacion: n,
                alMarcar: _marcando == null ? () => _marcar(n) : null,
                alVerPlan: n.contextoTipo == 'mantenimiento' && n.contextoMaquinaId != null
                    ? () => context.push('/plan-mantenimiento/${n.contextoMaquinaId}')
                    : null,
                alPreguntar: () {
                  final tipo = n.contextoTipo;
                  final id = tipo == 'alerta' ? n.contextoAlertaId : n.contextoMaquinaId;
                  if (id != null) {
                    mostrarHojaDeChat(context, ref, contextoTipo: tipo, contextoId: id);
                  }
                },
              ),
            ),
        ]),
      ),
    );
  }
}
