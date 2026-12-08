import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/plantillas/plantillas.dart';

final logsDelSistemaProvider = FutureProvider.family<List<LogDeSistema>, ({String? nivel, String texto})>(
  (ref, filtro) => ref.watch(repositorioApiProvider).logsDelSistema(nivel: filtro.nivel, texto: filtro.texto),
);

String etiquetaDeNivel(Textos t, String nivel) => switch (nivel) {
      'aviso' => t.nivelAviso,
      'error' => t.nivelError,
      'critico' => t.nivelCritico,
      _ => t.nivelInfo,
    };

/// R-05: consulta de logs técnicos ya enmascarados por C-03. Sin datos de negocio (ADR 0042).
class LogsDelSistema extends ConsumerStatefulWidget {
  const LogsDelSistema({super.key});

  @override
  ConsumerState<LogsDelSistema> createState() => _EstadoLogs();
}

class _EstadoLogs extends ConsumerState<LogsDelSistema> {
  static const _niveles = <String?>[null, 'info', 'aviso', 'error', 'critico'];

  final _texto = TextEditingController();
  String? _nivel;
  String _consulta = '';

  @override
  void dispose() {
    _texto.dispose();
    super.dispose();
  }

  void _buscar() => setState(() => _consulta = _texto.text.trim());

  String _etiquetaNivel(Textos t, String? nivel) =>
      nivel == null ? t.todosLosNiveles : etiquetaDeNivel(t, nivel);

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final filtro = (nivel: _nivel, texto: _consulta);
    final logs = ref.watch(logsDelSistemaProvider(filtro));
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.e3, Tokens.margenLateral, 0),
        child: Row(children: [
          Expanded(
            child: CampoDeTexto(
              etiqueta: t.buscarEnLogs,
              controlador: _texto,
              alCambiar: (_) {},
            ),
          ),
          const SizedBox(width: Tokens.e2),
          IconButton.filledTonal(tooltip: t.buscarEnLogs, icon: const Icon(Icons.search), onPressed: _buscar),
          IconButton(tooltip: t.actualizar, icon: const Icon(Icons.refresh_outlined),
              onPressed: () => ref.invalidate(logsDelSistemaProvider(filtro))),
        ]),
      ),
      SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral, vertical: Tokens.e2),
        child: Row(children: [
          for (final nivel in _niveles)
            Padding(
              padding: const EdgeInsets.only(right: Tokens.e2),
              child: ChoiceChip(
                label: Text(_etiquetaNivel(t, nivel)),
                selected: _nivel == nivel,
                onSelected: (_) => setState(() => _nivel = nivel),
              ),
            ),
        ]),
      ),
      Expanded(
        child: PlantillaDeLista(
          estado: estadoDesdeAsync(logs),
          mensajeVacio: t.sinLogs,
          iconoVacio: Icons.article_outlined,
          alReintentar: () => ref.invalidate(logsDelSistemaProvider(filtro)),
          constructor: (items) => Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(children: [
              for (final log in items)
                Padding(
                  padding: const EdgeInsets.only(bottom: Tokens.e2),
                  child: _FilaDeLog(log: log, alTocar: () => _abrirDetalle(context, log, t)),
                ),
            ]),
          ),
        ),
      ),
    ]);
  }

  Future<void> _abrirDetalle(BuildContext context, LogDeSistema log, Textos t) => showDialog<void>(
        context: context,
        builder: (c) => AlertDialog(
          title: Text(t.detalleDelLog),
          content: SingleChildScrollView(
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
              _Dato(etiqueta: t.nivel, valor: etiquetaDeNivel(t, log.nivel)),
              _Dato(etiqueta: t.componente, valor: log.componente),
              if (log.evento.isNotEmpty) _Dato(etiqueta: t.evento, valor: log.evento),
              _Dato(etiqueta: t.mensaje, valor: log.mensaje),
              if (log.solicitud.isNotEmpty) _Dato(etiqueta: t.solicitud, valor: log.solicitud),
              if (log.traza.isNotEmpty) _Dato(etiqueta: 'traza_id', valor: log.traza),
              _Dato(etiqueta: t.fecha, valor: log.creado),
            ]),
          ),
          actions: [TextButton(onPressed: () => Navigator.of(c).pop(), child: Text(t.cerrar))],
        ),
      );
}

class _FilaDeLog extends StatelessWidget {
  const _FilaDeLog({required this.log, required this.alTocar});
  final LogDeSistema log;
  final VoidCallback alTocar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    return InkWell(
      onTap: alTocar,
      borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
      child: Container(
        decoration: BoxDecoration(
          border: Border.all(color: esquema.outline),
          borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
        ),
        padding: const EdgeInsets.all(Tokens.e3),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            _ChipDeNivel(nivel: log.nivel),
            const SizedBox(width: Tokens.e2),
            Expanded(child: Text(log.componente, style: Theme.of(context).textTheme.labelLarge)),
            Text(_fechaCorta(context, log.creado), style: Theme.of(context).textTheme.bodyMedium),
          ]),
          const SizedBox(height: Tokens.e2),
          Text(log.mensaje, maxLines: 3, overflow: TextOverflow.ellipsis,
              style: Theme.of(context).textTheme.bodyLarge),
          if (log.solicitud.isNotEmpty) ...[
            const SizedBox(height: Tokens.e1),
            Row(children: [
              Icon(Icons.link, size: 16, color: esquema.onSurfaceVariant),
              const SizedBox(width: Tokens.e1),
              Flexible(child: Text('${t.solicitud}: ${log.solicitud}',
                  style: Theme.of(context).textTheme.bodyMedium)),
            ]),
          ],
        ]),
      ),
    );
  }

  String _fechaCorta(BuildContext context, String iso) {
    final fecha = DateTime.tryParse(iso)?.toLocal();
    if (fecha == null) return iso;
    final material = MaterialLocalizations.of(context);
    return '${material.formatShortDate(fecha)} ${material.formatTimeOfDay(TimeOfDay.fromDateTime(fecha), alwaysUse24HourFormat: true)}';
  }
}

class _ChipDeNivel extends StatelessWidget {
  const _ChipDeNivel({required this.nivel});
  final String nivel;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    final riesgo = Theme.of(context).extension<ColoresDeRiesgo>();
    final estilo = switch (nivel) {
      'aviso' => riesgo?.medio,
      'error' => riesgo?.alto,
      _ => null,
    };
    final esCritico = nivel == 'critico';
    final fondo = esCritico ? esquema.errorContainer : estilo?.fondo ?? esquema.primaryContainer;
    final texto = esCritico ? esquema.onErrorContainer : estilo?.texto ?? esquema.onPrimaryContainer;
    final icono = switch (nivel) {
      'aviso' => Icons.warning_amber_rounded,
      'error' => Icons.error_outline,
      'critico' => Icons.report_outlined,
      _ => Icons.info_outline,
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Tokens.e2, vertical: Tokens.e1),
      decoration: BoxDecoration(color: fondo, borderRadius: BorderRadius.circular(Tokens.rRadioChip)),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(icono, size: 16, color: texto),
        const SizedBox(width: Tokens.e1),
        Text(etiquetaDeNivel(t, nivel), style: Theme.of(context).textTheme.labelLarge?.copyWith(color: texto)),
      ]),
    );
  }
}

class _Dato extends StatelessWidget {
  const _Dato({required this.etiqueta, required this.valor});
  final String etiqueta, valor;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: Tokens.e2),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(etiqueta, style: Theme.of(context).textTheme.labelLarge),
          SelectableText(valor, style: Theme.of(context).textTheme.bodyMedium),
        ]),
      );
}
