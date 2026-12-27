import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/mantenimiento_providers.dart';
import 'dialogo_de_datos.dart';

/// Las Máquinas ordenadas por su próxima revisión, con el costo aproximado de que se detengan (ADR 0069).
class PantallaMantenimiento extends ConsumerWidget {
  const PantallaMantenimiento({super.key});

  Future<void> _anotar(BuildContext context, WidgetRef ref, EstimacionItem e) async {
    final guardado = await showDialog<bool>(context: context, builder: (_) => DialogoDeDatos(estimacion: e));
    if (guardado == true) ref.invalidate(mantenimientoProvider);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final enLinea = ref.watch(conexionProvider);
    return ListaPerezosa<EstimacionItem>(
      estado: estadoDesdeAsync(ref.watch(mantenimientoProvider)),
      mensajeVacio: t.sinMaquinas,
      iconoVacio: Icons.event_busy_outlined,
      alReintentar: () => ref.invalidate(mantenimientoProvider),
      padding: const EdgeInsets.all(Tokens.margenLateral),
      itemBuilder: (context, e) => TarjetaDeEstimacion(
        estimacion: e,
        alVerPlan: () => context.push('/plan-mantenimiento/${e.id}'),
        alAnotar: enLinea ? () => _anotar(context, ref, e) : null,
        alRegistrar: () => context.push('/paros/nuevo?maquina=${e.id}&tipo=planificado'),
      ),
    );
  }
}
