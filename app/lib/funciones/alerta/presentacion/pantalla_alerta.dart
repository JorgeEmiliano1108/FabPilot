import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../asistente/presentacion/hoja_de_chat.dart';
import 'hoja_de_evidencia.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/alertas_providers.dart';

/// P4 · Alerta y Diagnóstico (DESIGN §8): el diagnóstico cita IDs de Evidencia; sin datos,
/// «sin evidencia suficiente» es un resultado válido, no un error (CONTEXTO.md).
class PantallaAlerta extends ConsumerWidget {
  const PantallaAlerta({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final alertaId = int.tryParse(GoRouterState.of(context).pathParameters['alertaId'] ?? '');
    if (alertaId == null) {
      return EstadoVacio(icono: Icons.notification_important_outlined, mensaje: t.sinAlertas);
    }

    return PlantillaDeDetalle<AlertaItem>(
      estado: estadoDesdeAsync(ref.watch(alertaProvider(alertaId))),
      mensajeVacio: t.sinAlertas,
      iconoVacio: Icons.notification_important_outlined,
      alReintentar: () => ref.invalidate(alertaProvider(alertaId)),
      constructor: (alerta) {
        final diag = alerta.diagnostico;
        final estadoDiagnostico = estadoDeDiagnostico(diag?.estado);
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          TarjetaDeAlerta(
            alerta: alerta,
            accion: IconButton(
              tooltip: t.preguntarAlAsistente,
              icon: const LogoFabPilot(tamano: 28),
              onPressed: () => mostrarHojaDeChat(
                context, ref,
                contextoTipo: 'alerta', contextoId: alerta.id,
                titulo: t.chatTitulo, diagnostico: diag,
              ),
            ),
          ),
          const SizedBox(height: Tokens.e4),
          if (estadoDiagnostico == EstadoDeDominio.enProceso) ...[
            IndicadorDeProgreso(mensaje: _etapa(t, diag?.etapa ?? '')),
            const SizedBox(height: Tokens.e4),
          ],
          if (alerta.ficha != null) ...[
            TarjetaDeFicha(ficha: alerta.ficha!),
            const SizedBox(height: Tokens.e4),
          ],
          if (diag == null || diag.idsCitados.isEmpty)
            Text(t.evidenciaVacia, style: Theme.of(context).textTheme.titleMedium),
          if (diag != null && estadoDiagnostico == EstadoDeDominio.completo) ...[
            const SizedBox(height: Tokens.e4),
            BotoneraDeFeedback(
              etiqueta: t.feedbackUtilidad,
              alSi: () => _opinar(context, ref, alerta.id, 'util'),
              alNo: () => _opinar(context, ref, alerta.id, 'no_util'),
            ),
          ],
          if (diag != null && diag.idsCitados.isNotEmpty) ...[
            Text(t.evidenciaCitada, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: Tokens.e2),
            if (diag.evidenciaDetalle.isEmpty)
              for (final id in diag.idsCitados)
                FilaDeEvidencia(titulo: id, detalle: t.evidenciaCitadaDetalle)
            else
              for (final cita in diag.evidenciaDetalle)
                FilaDeEvidencia(
                  titulo: cita.resumen.isEmpty ? cita.referencia : cita.resumen,
                  detalle: cita.fuente.isNotEmpty && cita.pagina != null
                      ? '${cita.fuente} · p.${cita.pagina} · ${cita.referencia}'
                      : cita.fecha.isEmpty
                      ? '${cita.referencia} · ${t.evidenciaCitadaDetalle}'
                      : '${cita.referencia} · ${cita.fecha}',
                  alAbrir: destinoDeEvidencia(context, cita, alerta.maquinaId),
                ),
          ],
        ]);
      },
    );
  }

  Future<void> _opinar(BuildContext context, WidgetRef ref, int alertaId, String valor) async {
    final t = Textos.of(context);
    await ref.read(repositorioApiProvider).enviarFeedback(
      tipo: 'utilidad', referenciaId: alertaId, valor: valor);
    if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.feedbackGracias)));
  }

  String _etapa(Textos t, String etapa) => switch (etapa) {
        'leyendo_datos' => t.diagnosticoEtapaLeyendo,
        'redactando' => t.diagnosticoEtapaRedactando,
        'persistiendo' => t.diagnosticoEtapaGuardando,
        _ => t.diagnosticoAnalizando,
      };
}
