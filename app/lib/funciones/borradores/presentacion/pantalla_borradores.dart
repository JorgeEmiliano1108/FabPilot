import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';

final borradoresProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).borradores());

/// P5 · Borradores de orden: el Asistente de IA propone, el Administrador R-01 decide (principio rector).
class PantallaBorradores extends ConsumerWidget {
  const PantallaBorradores({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final esAdmin = ref.watch(sesionProvider).rol == Rol.r01;
    final estado = estadoDesdeAsync(ref.watch(borradoresProvider));

    return PlantillaDeLista(
      estado: estado,
      mensajeVacio: t.sinBorradores,
      iconoVacio: Icons.description_outlined,
      alReintentar: () => ref.invalidate(borradoresProvider),
      constructor: (borradores) => Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: Column(children: [
          for (final b in borradores)
            Padding(
              padding: const EdgeInsets.only(bottom: Tokens.e3),
              child: Column(children: [
                TarjetaDeBorrador(
                  borrador: b,
                  alAprobar: esAdmin ? () => _decidir(context, ref, b, aprobar: true) : null,
                  alRechazar: esAdmin ? () => _decidir(context, ref, b, aprobar: false) : null,
                ),
                if (esAdmin && b.estado == 'aprobado') ...[
                  const SizedBox(height: Tokens.e2),
                  BotoneraDeFeedback(
                    etiqueta: t.feedbackRepuesto,
                    alSi: () => _opinar(context, ref, b.id, 'correcto'),
                    alNo: () => _opinar(context, ref, b.id, 'incorrecto'),
                  ),
                ],
              ]),
            ),
        ]),
      ),
    );
  }

  Future<void> _opinar(BuildContext context, WidgetRef ref, int borradorId, String valor) async {
    final t = Textos.of(context);
    await ref.read(repositorioApiProvider).enviarFeedback(
      tipo: 'repuesto', referenciaId: borradorId, valor: valor);
    if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.feedbackGracias)));
  }

  /// RF-09 y principio rector: ninguna decisión se envía sin confirmación con resumen (P-22).
  Future<void> _decidir(BuildContext context, WidgetRef ref, BorradorItem b, {required bool aprobar}) async {
    final t = Textos.of(context);
    final confirmado = await mostrarConfirmacion(
      context,
      titulo: aprobar ? t.confirmarAprobacionTitulo : t.confirmarRechazoTitulo,
      resumen: [b.descripcion, '${b.cantidad} · \$${b.monto.toStringAsFixed(2)} MXN'],
      consecuencia: aprobar ? t.confirmarAprobacionConsecuencia : t.confirmarRechazoConsecuencia,
      confirmar: aprobar ? t.confirmarAprobar : t.confirmarRechazar,
      destructivo: !aprobar,
    );
    if (!confirmado) return;
    try {
      await ref.read(repositorioApiProvider).decidirBorrador(b.id, aprobar: aprobar);
      ref.invalidate(borradoresProvider);
    } on ErrorDelServidor catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }
}
