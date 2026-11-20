import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../datos/demo/estado.dart';
import '../../../nucleo/demo/modelos.dart';
import '../../../datos/demo/proveedores.dart';
import '../../../l10n/textos.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/organismos/organismos.dart';
import '../../../ui/plantillas/plantillas.dart';

/// P4 · Alerta y diagnóstico (DESIGN.md §8). Solo lectura: aquí no se aprueba nada.
class PantallaAlerta extends ConsumerWidget {
  const PantallaAlerta({super.key, required this.alertaId});
  final int alertaId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final async = ref.watch(alertaDemoProvider(alertaId));
    return PlantillaDeDetalle<AlertaDemo>(
      estado: estadoDeAsync(async, mensajeDeError: t.estadoErrorCuerpo),
      mensajeVacio: t.alertaVacio,
      iconoVacio: iconoVacioAlerta,
      alReintentar: () => ref.invalidate(alertaDemoProvider(alertaId)),
      constructor: (alerta) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        EncabezadoDeAlerta(alerta: alerta),
        if (alerta.estado == 'en_proceso') ...[
          const SizedBox(height: 16),
          IndicadorDeProgreso(mensaje: t.alertaEnProceso),
        ],
        TarjetaDeDiagnostico(alerta: alerta),
        EvidenciaDeAlerta(alerta: alerta),
        TarjetaDeRepuesto(
          alerta: alerta,
          alVerBorrador: alerta.borradorId == null ? null : () => context.push('/borradores/${alerta.borradorId}'),
        ),
      ]),
    );
  }
}
