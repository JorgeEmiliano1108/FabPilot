import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';

final planProvider = FutureProvider.family<PlanDeMantenimientoItem, int>(
  (ref, id) => ref.watch(repositorioApiProvider).planDeMantenimiento(id),
);

/// S4 · Plan de mantenimiento: fecha de compra, tareas aprobadas y procedencia.
/// No es una probabilidad de falla y no permite aprobar ni pagar.
class PantallaPlanDeMantenimiento extends ConsumerWidget {
  const PantallaPlanDeMantenimiento({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final id = int.tryParse(GoRouterState.of(context).pathParameters['maquinaId'] ?? '') ?? 0;
    return PlantillaDeDetalle<PlanDeMantenimientoItem>(
      estado: estadoDesdeAsync(ref.watch(planProvider(id))),
      mensajeVacio: t.sinMaquinas,
      iconoVacio: Icons.event_busy_outlined,
      alReintentar: () => ref.invalidate(planProvider(id)),
      constructor: (plan) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Text(plan.maquina.isEmpty ? '${t.maquina} ${plan.maquinaId}' : plan.maquina,
            style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: Tokens.e2),
        Text('${t.fechaCompraApp}: ${plan.fechaCompra ?? t.estadoSinFecha}',
            style: Theme.of(context).textTheme.bodyLarge),
        Text('${t.nivelDeRiesgo}: ${plan.nivelDeRiesgo}', style: Theme.of(context).textTheme.bodyMedium),
        const SizedBox(height: Tokens.e4),
        Text(t.planDeMantenimiento, style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: Tokens.e2),
        if (plan.tareas.isEmpty)
          Text(t.estadoSinConocimiento, style: Theme.of(context).textTheme.bodyLarge),
        for (final tarea in plan.tareas)
          Padding(
            padding: const EdgeInsets.only(bottom: Tokens.e3),
            child: TarjetaDeTareaDeMantenimiento(tarea: tarea),
          ),
      ]),
    );
  }
}
