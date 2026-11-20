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

/// Detalle de P5: resumen, origen y decisión con confirmación. La decisión es final.
class PantallaBorrador extends ConsumerStatefulWidget {
  const PantallaBorrador({super.key, required this.borradorId});
  final int borradorId;
  @override
  ConsumerState<PantallaBorrador> createState() => _EstadoBorrador();
}

class _EstadoBorrador extends ConsumerState<PantallaBorrador> {
  bool _decidiendo = false;

  Future<void> _decidir(BorradorDemo borrador, {required bool aprobar}) async {
    final t = Textos.of(context);
    final resumen = [
      borrador.repuestoNombre ?? borrador.descripcion,
      '${t.cantidad}: ${borrador.cantidad}',
      '${t.monto}: ${montoMxn(borrador.monto)}',
      '${t.maquina}: ${borrador.maquinaNombre}',
    ];
    String? motivo;
    if (aprobar) {
      if (!await confirmarDecision(context, aprobar: true, resumen: resumen)) return;
    } else {
      motivo = await pedirMotivoDeRechazo(context, resumen: resumen);
      if (motivo == null) return;
    }
    if (!mounted) return;
    setState(() => _decidiendo = true);
    try {
      final r = await ref.read(apiDemoProvider).decidir(borrador.id, aprobar: aprobar, motivo: motivo);
      ref.invalidate(borradorDemoProvider(borrador.id));
      ref.invalidate(borradoresDemoProvider);
      if (!mounted) return;
      mostrarAviso(context, aprobar ? '${t.borradorAprobado}: ${r.estado}' : t.borradorRechazado);
    } catch (_) {
      if (mounted) mostrarAviso(context, t.estadoErrorCuerpo);
    } finally {
      if (mounted) setState(() => _decidiendo = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final async = ref.watch(borradorDemoProvider(widget.borradorId));
    final dato = async.value;
    final pendiente = dato != null && dato.estado == 'pendiente';
    return PlantillaDeDetalle<BorradorDemo>(
      estado: estadoDeAsync(async, mensajeDeError: t.estadoErrorCuerpo),
      mensajeVacio: t.borradorVacio,
      iconoVacio: iconoVacioBorradores,
      alReintentar: () => ref.invalidate(borradorDemoProvider(widget.borradorId)),
      constructor: (borrador) => ResumenDeBorrador(
        borrador: borrador,
        alVerAlerta: borrador.alertaId == null ? null : () => context.push('/alerta/${borrador.alertaId}'),
      ),
      pie: pendiente
          ? Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              BotonPrincipal(texto: t.aprobar, alPulsar: _decidiendo ? null : () => _decidir(dato, aprobar: true)),
              const SizedBox(height: 16),
              BotonDestructivo(texto: t.rechazar, alPulsar: _decidiendo ? null : () => _decidir(dato, aprobar: false)),
            ])
          : null,
    );
  }
}
