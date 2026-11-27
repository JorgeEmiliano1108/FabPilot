import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';

final alertasProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).alertas());

/// P4 · Alerta y Diagnóstico (DESIGN §8): el diagnóstico cita IDs de Evidencia; sin datos,
/// «sin evidencia suficiente» es un resultado válido, no un error (CONTEXTO.md).
class PantallaAlerta extends ConsumerWidget {
  const PantallaAlerta({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final maquinaId = GoRouterState.of(context).pathParameters['maquinaId'];
    final async = ref.watch(alertasProvider);
    final estado = _seleccion(async, maquinaId);

    return PlantillaDeDetalle<AlertaItem>(
      estado: estado,
      mensajeVacio: t.sinAlertas,
      iconoVacio: Icons.notification_important_outlined,
      alReintentar: () => ref.invalidate(alertasProvider),
      constructor: (alerta) {
        final diag = alerta.diagnostico;
        final sinEvidencia = diag?.estado == 'sin_evidencia_suficiente';
        final explicacion = sinEvidencia
            ? t.sinEvidenciaDetalle
            : (diag?.causaProbable ?? '');
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text('${t.maquina} ${alerta.maquinaId}', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: Tokens.e3),
          ChipDeEstado(estado: switch (diag?.estado) {
            'sin_evidencia_suficiente' => EstadoDeDominio.sinEvidencia,
            'incompleto' => EstadoDeDominio.incompleto,
            _ => EstadoDeDominio.completo,
          }),
          const SizedBox(height: Tokens.e4),
          Text(explicacion, style: Theme.of(context).textTheme.bodyLarge),
          const SizedBox(height: Tokens.e4),
          if (diag == null || diag.idsCitados.isEmpty)
            Text(t.evidenciaVacia, style: Theme.of(context).textTheme.titleMedium),
          if (diag != null && diag.idsCitados.isNotEmpty) ...[
            Text(t.evidenciaCitada, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: Tokens.e2),
            for (final id in diag.idsCitados) FilaDeEvidencia(titulo: id, detalle: t.evidenciaCitadaDetalle),
          ],
        ]);
      },
    );
  }

  EstadoDePantalla<AlertaItem> _seleccion(AsyncValue<List<AlertaItem>> async, String? maquinaId) =>
      switch (estadoDesdeAsync(async)) {
        ConDatos(:final datos) => datos.any((a) => a.maquinaId.toString() == maquinaId)
            ? ConDatos(datos.firstWhere((a) => a.maquinaId.toString() == maquinaId))
            : const Vacio<AlertaItem>(),
        Cargando() => const Cargando<AlertaItem>(),
        Vacio() => const Vacio<AlertaItem>(),
        ErrorDePantalla(:final mensaje) => ErrorDePantalla<AlertaItem>(mensaje),
        SinConexion() => const SinConexion<AlertaItem>(null),
      };
}
