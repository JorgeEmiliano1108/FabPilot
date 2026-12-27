import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../datos/tablero_providers.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/moleculas/estado_vacio.dart';
import '../../../ui/plantillas/plantillas.dart';

/// RF-10 (P6): indicadores del mes para R-04. Los números vienen de C-03; sin datos no se inventan ceros.
class PantallaTablero extends ConsumerWidget {
  const PantallaTablero({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    return PlantillaDeDetalle<TableroIndicadores>(
      estado: estadoDesdeAsync(ref.watch(tableroProvider)),
      mensajeVacio: t.tableroSinDatos,
      iconoVacio: Icons.insights_outlined,
      alReintentar: () => ref.invalidate(tableroProvider),
      constructor: (datos) {
        if (datos.sinDatos) {
          return EstadoVacio(
            icono: Icons.insights_outlined,
            mensaje: t.tableroSinDatos,
            accion: t.estadoVacioAccion,
            alAccionar: () => ref.invalidate(tableroProvider),
          );
        }
        final filas = <(String, String?)>[
          (t.tableroHorasParo, _numero(datos.horasParo)),
          (t.tableroCostoParos, datos.costoParos == null ? null : '\$${datos.costoParos!.toStringAsFixed(2)} MXN'),
          (t.tableroDisponibilidad, _porcentaje(datos.disponibilidad)),
          (t.tableroMtbf, _numero(datos.mtbf)),
          (t.tableroMttr, _numero(datos.mttr)),
          (t.tableroPrecision, _porcentaje(datos.precision)),
        ];
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Semantics(header: true, child: Text(datos.mes, style: Theme.of(context).textTheme.headlineSmall)),
          const SizedBox(height: Tokens.e3),
          for (final (etiqueta, valor) in filas)
            Padding(
              padding: const EdgeInsets.only(bottom: Tokens.e2),
              child: Card(child: ListTile(title: Text(etiqueta), trailing: Text(valor ?? '—'))),
            ),
          if (datos.parosSinCosto > 0) Text(t.tableroParosSinCosto(datos.parosSinCosto)),
        ]);
      },
    );
  }

  static String? _numero(double? valor) => valor?.toStringAsFixed(1);

  static String? _porcentaje(double? valor) => valor == null ? null : '${valor.toStringAsFixed(1)} %';
}
