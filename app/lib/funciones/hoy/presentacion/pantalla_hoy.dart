import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../datos/hoy_providers.dart';

/// Cola «Hoy» (Dirección A): inicio exclusivo del Administrador (R-01).
/// El servidor prioriza; la pantalla solo pinta los tres grupos y conserva
/// los estados independientes que vienen en el payload (carga parcial).
class PantallaHoy extends ConsumerWidget {
  const PantallaHoy({super.key});

  Future<void> _refrescar(WidgetRef ref) async {
    ref.invalidate(hoyProvider);
    try {
      await ref.read(hoyProvider.future);
    } catch (_) {
      // El grupo o la pantalla muestran el error; el refresco no lanza.
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    final estado = estadoDesdeAsync(ref.watch(hoyProvider));

    return RefreshIndicator(
      onRefresh: () => _refrescar(ref),
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.margenLateral, Tokens.margenLateral, Tokens.e6),
        children: [
          Text(
            MaterialLocalizations.of(context).formatFullDate(DateTime.now()),
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: Tokens.e4),
          ...switch (estado) {
            Cargando() => const [
                BloqueEsqueleto(alto: 96),
                SizedBox(height: Tokens.e2),
                BloqueEsqueleto(alto: 96),
              ],
            ErrorDePantalla(:final mensaje) => [
                Row(children: [
                  Expanded(child: Text(mensaje)),
                  TextButton(onPressed: () => ref.invalidate(hoyProvider), child: Text(t.reintentar)),
                ]),
              ],
            SinConexion(:final guardados, :final actualizadoEn) => [
                BannerDeDatosGuardados(actualizadoEn: actualizadoEn),
                const SizedBox(height: Tokens.e2),
                if (guardados != null) ..._contenido(context, t, ref, guardados) else Text(t.sinDatosGuardados),
              ],
            Vacio() => _contenido(context, t, ref, ColaDeHoy.vacia),
            ConDatos(:final datos) => _contenido(context, t, ref, datos),
          },
        ],
      ),
    );
  }

  List<Widget> _contenido(BuildContext context, Textos t, WidgetRef ref, ColaDeHoy cola) {
    if (cola.todoVacio && !cola.hayError) {
      return [
        EstadoVacio(
          icono: Icons.check_circle_outline,
          mensaje: '${t.hubTodoEnOrden}. ${t.hubTodoEnOrdenDetalle}',
          accion: t.tituloMaquinas,
          alAccionar: () => context.go('/maquinas'),
        ),
      ];
    }
    return [
      if (cola.hayError) ...[
        BannerDeEstado(tipo: TipoDeBanner.advertencia, mensaje: t.hoyCargaParcial),
        const SizedBox(height: Tokens.e4),
      ],
      _GrupoDeHoy(titulo: t.hoyRequiereDecision, grupo: cola.decision, alReintentar: () => ref.invalidate(hoyProvider)),
      _GrupoDeHoy(titulo: t.hoyEnOperacion, grupo: cola.operacion, alReintentar: () => ref.invalidate(hoyProvider)),
      _GrupoDeHoy(titulo: t.hoyMantenimiento, grupo: cola.mantenimiento, alReintentar: () => ref.invalidate(hoyProvider)),
      _GrupoDeHoy(titulo: t.hoyEnAnalisis, grupo: cola.analisis, alReintentar: () => ref.invalidate(hoyProvider)),
    ];
  }
}

/// Un grupo del payload: si el servidor lo marcó con error, se explica y se
/// reintenta solo; los otros grupos no se tocan.
class _GrupoDeHoy extends StatelessWidget {
  const _GrupoDeHoy({required this.titulo, required this.grupo, required this.alReintentar});
  final String titulo;
  final GrupoDeHoy grupo;
  final VoidCallback alReintentar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    if (grupo.error == null && grupo.items.isEmpty) return const SizedBox.shrink();
    final visibles = grupo.items.take(5).toList();
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(titulo, style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: Tokens.e2),
      if (grupo.error != null)
        Row(children: [
          const Icon(Icons.error_outline, size: 18),
          const SizedBox(width: Tokens.e1),
          Expanded(child: Text(grupo.error!, style: Theme.of(context).textTheme.bodyMedium)),
          TextButton(onPressed: alReintentar, child: Text(t.reintentar)),
        ])
      else ...[
        for (final item in visibles) _TarjetaDeHoy(item: item),
        if (grupo.items.length > visibles.length)
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(
              onPressed: () => context.go('/maquinas'),
              child: Text('${t.tituloMaquinas} (${grupo.items.length})'),
            ),
          ),
      ],
      const SizedBox(height: Tokens.e4),
    ]);
  }
}

class _TarjetaDeHoy extends StatelessWidget {
  const _TarjetaDeHoy({required this.item});
  final ItemDeHoy item;

  EstadoDeDominio get _chip => switch (item.tipo) {
        'borrador' => EstadoDeDominio.borrador,
        'paro' => item.estado == 'abierto' ? EstadoDeDominio.abierto : EstadoDeDominio.cerrado,
        'mantenimiento' => EstadoDeDominio.mantenimiento,
        _ => estadoDeDiagnostico(item.estado),
      };

  /// Una alerta la dispara una regla por umbral (sistema); solo el borrador es del asistente.
  OrigenDelContenido get _origen => switch (item.tipo) {
        'alerta' => OrigenDelContenido.sistema,
        'borrador' => OrigenDelContenido.sugerenciaIA,
        _ => OrigenDelContenido.datoRegistrado,
      };

  void _abrir(BuildContext context) => switch (item.tipo) {
        'alerta' => context.push('/alertas/${item.id}'),
        'borrador' => context.go('/borradores'),
        // ADR 0062: el aviso de mantenimiento abre el Plan de la Máquina cuando lo conoce.
        'mantenimiento' when item.maquinaId > 0 => context.push('/plan-mantenimiento/${item.maquinaId}'),
        'mantenimiento' => context.go('/maquinas'),
        _ => context.go('/paros'),
      };

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: Tokens.e2),
      child: InkWell(
        onTap: () => _abrir(context),
        child: Container(
          padding: const EdgeInsets.all(Tokens.e4),
          decoration: BoxDecoration(
            color: esquema.surfaceContainerLowest,
            border: Border.all(color: esquema.outline),
            borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
          ),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            EtiquetaDeOrigen(origen: _origen),
            const SizedBox(height: Tokens.e2),
            Text(item.titulo, style: Theme.of(context).textTheme.titleMedium),
            if (item.detalle.isNotEmpty) ...[
              const SizedBox(height: Tokens.e1),
              Text(item.detalle, style: Theme.of(context).textTheme.bodyMedium),
            ],
            const SizedBox(height: Tokens.e2),
            Wrap(spacing: Tokens.e2, runSpacing: Tokens.e1, crossAxisAlignment: WrapCrossAlignment.center, children: [
              ChipDeEstado(estado: _chip),
              if (item.maquinaNombre.isNotEmpty) Text(item.maquinaNombre, style: Theme.of(context).textTheme.bodyMedium),
            ]),
          ]),
        ),
      ),
    );
  }
}
