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
import '../../paros/datos/cola_offline_providers.dart';
import '../../../nucleo/navegacion/disposicion.dart';
import '../../alerta/presentacion/detalle_de_alerta.dart';
import '../datos/hoy_providers.dart';

/// Hoy (P-28), pantalla inicial del Técnico (ADR 0066): «Lo primero», «Después» y «Registrar paro» fijo.
/// El orden es el del servidor; la pantalla no reordena. Cada grupo conserva su propio error (carga parcial).
class PantallaHoy extends ConsumerStatefulWidget {
  const PantallaHoy({super.key});

  @override
  ConsumerState<PantallaHoy> createState() => _EstadoHoy();
}

class _EstadoHoy extends ConsumerState<PantallaHoy> {
  static const _visibles = 5;

  /// Grupos que la persona desplegó con «Ver todo».
  final _abiertos = <String>{};

  /// Con dos paneles, la alerta que se ve a la derecha.
  int? _alerta;
  bool _dosPaneles = false;
  int? _enPanel;

  Future<void> _refrescar() async {
    ref.invalidate(hoyProvider);
    try {
      await ref.read(hoyProvider.future);
    } catch (_) {
      // El grupo o la pantalla muestran el error; el refresco no lanza.
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final porEnviar = ref.watch(parosPendientesProvider).value?.length ?? 0;
    final estado = estadoDesdeAsync(ref.watch(hoyProvider));

    final cola = ref.watch(hoyProvider).value;
    final alertas = [
      if (cola != null)
        for (final g in [cola.decision, cola.operacion, cola.mantenimiento, cola.analisis])
          for (final x in g.items)
            if (x.tipo == 'alerta') x.id,
    ];
    return LayoutBuilder(builder: (context, limites) {
      _dosPaneles = cabenDosPaneles(limites.maxWidth) && alertas.isNotEmpty;
      _enPanel = _dosPaneles ? (alertas.contains(_alerta) ? _alerta : alertas.first) : null;
      final lista = RefreshIndicator(
        onRefresh: _refrescar,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.margenLateral, Tokens.margenLateral, Tokens.e6),
          children: [
            Text(
              MaterialLocalizations.of(context).formatFullDate(DateTime.now()),
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: Tokens.e4),
            if (porEnviar > 0) ...[
              BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: t.hoyPorEnviar(porEnviar)),
              TextButton(onPressed: () => context.go('/paros'), child: Text(t.hubIrAParos)),
              const SizedBox(height: Tokens.e2),
            ],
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
                  if (guardados != null) ..._contenido(t, guardados) else Text(t.sinDatosGuardados),
                ],
              Vacio() => _contenido(t, ColaDeHoy.vacia),
              ConDatos(:final datos) => _contenido(t, datos),
            },
          ],
        ),
      );
      final columna = Column(children: [
        Expanded(child: Align(alignment: Alignment.topCenter, child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 720), child: lista))),
        BarraDeAccion(
          child: BotonPrincipal(texto: t.registrarParo, planta: true, alPulsar: () => context.push('/paros/nuevo')),
        ),
      ]);
      if (!_dosPaneles) return columna;
      return Row(children: [
        SizedBox(width: 400, child: columna),
        const VerticalDivider(width: 1),
        Expanded(child: DetalleDeAlerta(alertaId: _enPanel!)),
      ]);
    });
  }

  List<Widget> _contenido(Textos t, ColaDeHoy cola) {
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
    final grupos = [
      (t.hoyRequiereDecision, cola.decision),
      (t.hoyEnOperacion, cola.operacion),
      (t.hoyMantenimiento, cola.mantenimiento),
      (t.hoyEnAnalisis, cola.analisis),
    ];
    final primero = grupos.expand((g) => g.$2.items).firstOrNull;
    final hayDespues = grupos.any((g) => g.$2.error != null || g.$2.items.any((x) => x != primero));
    final titulo = Theme.of(context).textTheme.titleMedium;
    return [
      if (cola.hayError) ...[
        BannerDeEstado(tipo: TipoDeBanner.advertencia, mensaje: t.hoyCargaParcial),
        const SizedBox(height: Tokens.e4),
      ],
      if (primero != null) ...[
        Text(t.hoyLoPrimero, style: titulo),
        const SizedBox(height: Tokens.e2),
        TarjetaDestacada(
          origen: EtiquetaDeOrigen(origen: _origen(primero)),
          titulo: primero.titulo,
          detalle: primero.detalle,
          pie: _pie(primero),
          // Si esa alerta ya está abierta al lado, el botón no haría nada.
          accion: primero.tipo == 'alerta' && primero.id == _enPanel ? null : _accion(t, primero),
          alPulsar: () => _abrir(primero),
        ),
        const SizedBox(height: Tokens.e6),
      ],
      if (hayDespues) ...[
        Text(t.hoyDespues, style: titulo),
        const SizedBox(height: Tokens.e3),
        for (final (nombre, grupo) in grupos) ..._grupo(t, nombre, grupo, primero),
      ],
    ];
  }

  /// Un grupo del payload: si el servidor lo marcó con error, se explica y se
  /// reintenta solo; los otros grupos no se tocan.
  List<Widget> _grupo(Textos t, String nombre, GrupoDeHoy grupo, ItemDeHoy? primero) {
    final items = grupo.items.where((x) => x != primero).toList();
    if (grupo.error == null && items.isEmpty) return const [];
    final esquema = Theme.of(context).colorScheme;
    final visibles = _abiertos.contains(nombre) ? items : items.take(_visibles).toList();
    return [
      Text(nombre, style: Theme.of(context).textTheme.titleSmall),
      const SizedBox(height: Tokens.e2),
      if (grupo.error != null)
        Row(children: [
          const Icon(Icons.error_outline, size: 18),
          const SizedBox(width: Tokens.e1),
          Expanded(child: Text(grupo.error!, style: Theme.of(context).textTheme.bodyMedium)),
          TextButton(onPressed: () => ref.invalidate(hoyProvider), child: Text(t.reintentar)),
        ])
      else
        Material(
          color: esquema.surfaceContainerLowest,
          clipBehavior: Clip.antiAlias,
          shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta), side: BorderSide(color: esquema.outlineVariant)),
          child: Column(children: [
            for (var i = 0; i < visibles.length; i++) ...[
              if (i > 0) const Divider(height: 1),
              FilaDeCola(
                origen: EtiquetaDeOrigen(origen: _origen(visibles[i])),
                titulo: visibles[i].titulo,
                detalle: visibles[i].detalle,
                pie: _pie(visibles[i]),
                elegida: visibles[i].tipo == 'alerta' && visibles[i].id == _enPanel,
                alPulsar: () => _abrir(visibles[i]),
              ),
            ],
          ]),
        ),
      if (items.length > visibles.length)
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton(
            onPressed: () => setState(() => _abiertos.add(nombre)),
            child: Text(t.hoyVerTodo(grupo.items.length)),
          ),
        ),
      const SizedBox(height: Tokens.e4),
    ];
  }

  List<Widget> _pie(ItemDeHoy item) => [
        if (_chip(item) != EstadoDeDominio.completo) ChipDeEstado(estado: _chip(item)),
        if (item.maquinaNombre.isNotEmpty && item.maquinaNombre != item.titulo)
          Text(item.maquinaNombre, style: Theme.of(context).textTheme.bodyMedium),
      ];

  EstadoDeDominio _chip(ItemDeHoy item) => switch (item.tipo) {
        'borrador' => EstadoDeDominio.borrador,
        'paro' => item.estado == 'abierto' ? EstadoDeDominio.abierto : EstadoDeDominio.cerrado,
        'mantenimiento' => EstadoDeDominio.mantenimiento,
        _ => estadoDeDiagnostico(item.estado),
      };

  /// Una alerta la dispara una regla por umbral (sistema); solo el borrador es del asistente.
  OrigenDelContenido _origen(ItemDeHoy item) => switch (item.tipo) {
        'alerta' => OrigenDelContenido.sistema,
        'borrador' => OrigenDelContenido.sugerenciaIA,
        _ => OrigenDelContenido.datoRegistrado,
      };

  String _accion(Textos t, ItemDeHoy item) => switch (item.tipo) {
        'alerta' => t.hoyRevisarAlerta,
        'borrador' => t.hoyRevisarBorrador,
        'mantenimiento' when item.maquinaId > 0 => t.hoyVerPlan,
        'mantenimiento' => t.tituloMaquinas,
        _ => t.hubIrAParos,
      };

  void _abrir(ItemDeHoy item) => switch (item.tipo) {
        'alerta' when _dosPaneles => setState(() => _alerta = item.id),
        'alerta' => context.push('/alertas/${item.id}'),
        'borrador' => context.go('/borradores'),
        // ADR 0062: el aviso de mantenimiento abre el Plan de la Máquina cuando lo conoce.
        'mantenimiento' when item.maquinaId > 0 => context.push('/plan-mantenimiento/${item.maquinaId}'),
        'mantenimiento' => context.go('/maquinas'),
        _ => context.go('/paros'),
      };
}
