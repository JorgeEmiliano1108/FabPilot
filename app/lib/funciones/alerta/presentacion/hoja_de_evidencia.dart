import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';

/// Destino de una Evidencia, si lo tiene. `L-` (lectura) no tiene endpoint
/// individual: se queda como texto expandible, sin fingir interactividad.
VoidCallback? destinoDeEvidencia(BuildContext context, EvidenciaItem cita, int maquinaId) {
  final referencia = cita.referencia;
  if (referencia.startsWith('A-')) {
    final id = int.tryParse(referencia.substring(2));
    return id == null ? null : () => context.push('/alertas/$id');
  }
  if (referencia.startsWith('P-')) {
    final id = int.tryParse(referencia.substring(2));
    return id == null ? null : () => _mostrarParo(context, referencia, id);
  }
  if (referencia.startsWith('M-')) {
    final id = int.tryParse(referencia.substring(2).split('#').first);
    return id == null ? null : () => _mostrarManual(context, cita, id);
  }
  if (referencia.startsWith('F-') || referencia.startsWith('C-')) {
    return () => context.push('/maquinas/$maquinaId');
  }
  return null;
}

Future<void> _mostrarParo(BuildContext context, String referencia, int id) => showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _HojaDeParo(referencia: referencia, id: id),
    );

Future<void> _mostrarManual(BuildContext context, EvidenciaItem cita, int id) => showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _HojaDeManual(cita: cita, id: id),
    );

/// Marco común: título, cerrar y contenido desplazable con altura acotada.
class MarcoDeHoja extends StatelessWidget {
  const MarcoDeHoja({super.key, required this.titulo, required this.child});
  final String titulo;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    // El teclado no encoge una hoja modal: se resta del alto y se empuja la hoja por encima.
    final teclado = MediaQuery.viewInsetsOf(context).bottom;
    final alto = MediaQuery.sizeOf(context).height - teclado;
    return AnimatedPadding(
      duration: const Duration(milliseconds: 150),
      curve: Curves.easeOut,
      padding: EdgeInsets.only(bottom: teclado),
      child: SafeArea(
        child: ConstrainedBox(
          key: const Key('marco-de-hoja'),
          constraints: BoxConstraints(maxHeight: alto * 0.8),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.e2, Tokens.e2, Tokens.margenLateral),
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Row(children: [
                Expanded(child: Text(titulo, style: Theme.of(context).textTheme.titleMedium)),
                IconButton(tooltip: t.cerrar, icon: const Icon(Icons.close), onPressed: () => Navigator.of(context).pop()),
              ]),
              Flexible(child: SingleChildScrollView(child: Padding(padding: const EdgeInsets.only(right: Tokens.e2), child: child))),
            ]),
          ),
        ),
      ),
    );
  }
}

class _HojaDeParo extends ConsumerStatefulWidget {
  const _HojaDeParo({required this.referencia, required this.id});
  final String referencia;
  final int id;

  @override
  ConsumerState<_HojaDeParo> createState() => _EstadoHojaDeParo();
}

class _EstadoHojaDeParo extends ConsumerState<_HojaDeParo> {
  late Future<ParoItem> _futuro;

  @override
  void initState() {
    super.initState();
    _futuro = ref.read(repositorioApiProvider).paro(widget.id);
  }

  void _reintentar() => setState(() => _futuro = ref.read(repositorioApiProvider).paro(widget.id));

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return MarcoDeHoja(
      titulo: t.evidenciaTituloParo(widget.referencia),
      child: FutureBuilder<ParoItem>(
        future: _futuro,
        builder: (context, instantanea) {
          if (instantanea.connectionState != ConnectionState.done) {
            return const BloqueEsqueleto(alto: 96);
          }
          final paro = instantanea.data;
          if (paro == null) {
            return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(t.errorGuardar),
              const SizedBox(height: Tokens.e2),
              BotonSecundario(texto: t.reintentar, alPulsar: _reintentar),
            ]);
          }
          final material = MaterialLocalizations.of(context);
          final inicio = paro.inicio.toLocal();
          final fin = paro.fin?.toLocal();
          String fecha(DateTime d) =>
              '${material.formatShortDate(d)} · ${material.formatTimeOfDay(TimeOfDay.fromDateTime(d), alwaysUse24HourFormat: true)}';
          return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const EtiquetaDeOrigen(origen: OrigenDelContenido.datoRegistrado),
            const SizedBox(height: Tokens.e2),
            Text(paro.causa, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: Tokens.e2),
            ChipDeEstado(estado: paro.fin == null ? EstadoDeDominio.abierto : EstadoDeDominio.cerrado),
            const SizedBox(height: Tokens.e2),
            Text('${t.horaInicio}: ${fecha(inicio)}', style: Theme.of(context).textTheme.bodyMedium),
            Text('${t.horaFin}: ${fin == null ? '—' : fecha(fin)}', style: Theme.of(context).textTheme.bodyMedium),
            Text(paro.tipo == 'planificado' ? t.planificado : t.noPlanificado, style: Theme.of(context).textTheme.bodyMedium),
            const SizedBox(height: Tokens.e3),
            Text(t.evidenciaSoloLectura, style: Theme.of(context).textTheme.bodyMedium),
          ]);
        },
      ),
    );
  }
}

class _HojaDeManual extends ConsumerStatefulWidget {
  const _HojaDeManual({required this.cita, required this.id});
  final EvidenciaItem cita;
  final int id;

  @override
  ConsumerState<_HojaDeManual> createState() => _EstadoHojaDeManual();
}

class _EstadoHojaDeManual extends ConsumerState<_HojaDeManual> {
  late Future<ManualItem> _futuro;

  @override
  void initState() {
    super.initState();
    _futuro = ref.read(repositorioApiProvider).manual(widget.id);
  }

  void _reintentar() => setState(() => _futuro = ref.read(repositorioApiProvider).manual(widget.id));

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return MarcoDeHoja(
      titulo: t.evidenciaTituloManual(widget.cita.referencia),
      child: FutureBuilder<ManualItem>(
        future: _futuro,
        builder: (context, instantanea) {
          if (instantanea.connectionState != ConnectionState.done) {
            return const BloqueEsqueleto(alto: 240);
          }
          final manual = instantanea.data;
          if (manual == null) {
            return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(t.errorGuardar),
              const SizedBox(height: Tokens.e2),
              BotonSecundario(texto: t.reintentar, alPulsar: _reintentar),
            ]);
          }
          return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const EtiquetaDeOrigen(origen: OrigenDelContenido.sistema),
            const SizedBox(height: Tokens.e2),
            Text('${manual.fuente} · ${manual.marca} ${manual.modelo}', style: Theme.of(context).textTheme.titleMedium),
            if (widget.cita.pagina != null)
              Text('p. ${widget.cita.pagina}', style: Theme.of(context).textTheme.bodyMedium),
            const SizedBox(height: Tokens.e3),
            SelectableText(manual.markdown, style: Theme.of(context).textTheme.bodyMedium),
            const SizedBox(height: Tokens.e3),
            Text(t.evidenciaManualAprobado, style: Theme.of(context).textTheme.bodyMedium),
          ]);
        },
      ),
    );
  }
}
