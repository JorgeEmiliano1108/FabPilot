import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/sesion/sesion.dart';
import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/navegacion/disposicion.dart';
import '../../asistente/presentacion/hoja_de_chat.dart';
import 'hoja_de_evidencia.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/alertas_providers.dart';

/// El diagnóstico de una Alerta, para su ruta y para el panel de Hoy. Cita IDs de Evidencia; sin datos,
/// «sin evidencia suficiente» es un resultado válido, no un error (CONTEXT.md). Se lee causa → evidencia
/// → ficha, en una columna o, si caben, con la evidencia al lado.
class DetalleDeAlerta extends ConsumerWidget {
  const DetalleDeAlerta({super.key, required this.alertaId});
  final int alertaId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    return PlantillaDeDetalle<AlertaItem>(
      estado: estadoDesdeAsync(ref.watch(alertaProvider(alertaId))),
      mensajeVacio: t.sinAlertas,
      iconoVacio: Icons.notification_important_outlined,
      alReintentar: () => ref.invalidate(alertaProvider(alertaId)),
      constructor: (alerta) {
        final diag = alerta.diagnostico;
        final estadoDiagnostico = estadoDeDiagnostico(diag?.estado);
        final causa = <Widget>[
          TarjetaDeAlerta(
            alerta: alerta,
            accion: !ref.watch(sesionProvider).asistenteHabilitado ? null : IconButton(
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
        ];
        final evidencia = <Widget>[
          ...filasDeEvidencia(context, alerta),
        ];
        final demas = <Widget>[
          if (alerta.ficha != null) ...[
            TarjetaDeFicha(ficha: alerta.ficha!),
            const SizedBox(height: Tokens.e4),
          ],
          if (diag != null && estadoDiagnostico == EstadoDeDominio.completo) ...[
            const SizedBox(height: Tokens.e4),
            BotoneraDeFeedback(
              etiqueta: t.feedbackUtilidad,
              alSi: () => _opinar(context, ref, alerta.id, 'util'),
              alNo: () => _opinar(context, ref, alerta.id, 'no_util'),
            ),
          ],
        ];
        return LayoutBuilder(builder: (context, limites) {
          Widget columna(List<Widget> hijos) =>
              Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: hijos);
          if (!cabenDosPaneles(limites.maxWidth + 2 * Tokens.margenLateral)) {
            return columna([...causa, ...evidencia, const SizedBox(height: Tokens.e4), ...demas]);
          }
          return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Expanded(child: columna([...causa, ...demas])),
            const SizedBox(width: Tokens.e6),
            Expanded(child: columna(evidencia)),
          ]);
        });
      },
    );
  }

  Future<void> _opinar(BuildContext context, WidgetRef ref, int alertaId, String valor) async {
    final t = Textos.of(context);
    await ref.read(opinarDeAlertaProvider)(alertaId: alertaId, valor: valor);
    if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.feedbackGracias)));
  }

  String _etapa(Textos t, String etapa) => switch (etapa) {
        'leyendo_datos' => t.diagnosticoEtapaLeyendo,
        'redactando' => t.diagnosticoEtapaRedactando,
        'persistiendo' => t.diagnosticoEtapaGuardando,
        _ => t.diagnosticoAnalizando,
      };
}

/// La evidencia que cita el diagnóstico, o que no la hay. La comparten la Alerta y el porqué de un borrador.
List<Widget> filasDeEvidencia(BuildContext context, AlertaItem alerta) {
  final t = Textos.of(context);
  final diag = alerta.diagnostico;
  if (diag == null || diag.idsCitados.isEmpty) {
    return [Text(t.evidenciaVacia, style: Theme.of(context).textTheme.titleMedium)];
  }
  return [
    Text(t.evidenciaCitada, style: Theme.of(context).textTheme.titleMedium),
    const SizedBox(height: Tokens.e2),
    if (diag.evidenciaDetalle.isEmpty)
      for (final id in diag.idsCitados) FilaDeEvidencia(titulo: id, detalle: t.evidenciaCitadaDetalle)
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
  ];
}
