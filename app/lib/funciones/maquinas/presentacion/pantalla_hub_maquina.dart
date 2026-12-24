import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/navegacion/disposicion.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../alerta/datos/alertas_providers.dart';
import '../../bitacora/datos/bitacora_providers.dart';
import '../../informe/datos/informe_providers.dart';
import '../../mantenimiento/datos/plan_providers.dart';
import '../../paros/datos/paros_notifier.dart';
import '../datos/maquinas_providers.dart';

/// Secciones del Hub. La ruta usa el nombre de la sección (`/maquinas/7/paros`),
/// salvo Resumen, que es `/maquinas/7`.
enum _Seccion {
  resumen(Icons.dashboard_outlined),
  alertas(Icons.notification_important_outlined),
  paros(Icons.build_circle_outlined),
  plan(Icons.event_available_outlined),
  historial(Icons.history_outlined),
  informe(Icons.description_outlined);

  const _Seccion(this.icono);
  final IconData icono;

  String etiqueta(Textos t) => switch (this) {
    _Seccion.resumen => t.hubResumen,
    _Seccion.alertas => t.hubAlertas,
    _Seccion.paros => t.tituloParos,
    _Seccion.plan => t.planDeMantenimiento,
    _Seccion.historial => t.tituloHistorial,
    _Seccion.informe => t.tituloInforme,
  };
}

String _rutaDe(int maquinaId, _Seccion seccion) => seccion == _Seccion.resumen
    ? '/maquinas/$maquinaId'
    : '/maquinas/$maquinaId/${seccion.name}';

/// Hub de la Máquina (Dirección B): una sola máquina como centro.
/// Compacto: Resumen con accesos a secciones y rutas hijas.
/// ≥600 dp: selector de sección siempre visible.
/// Nunca hay callejón sin salida: sin alertas muestra «Todo en orden» y el historial reciente.
class PantallaHubMaquina extends ConsumerStatefulWidget {
  const PantallaHubMaquina({super.key});

  @override
  ConsumerState<PantallaHubMaquina> createState() => _EstadoHub();
}

class _EstadoHub extends ConsumerState<PantallaHubMaquina> {
  int? _cerrando;

  int get _maquinaId =>
      int.tryParse(
        GoRouterState.of(context).pathParameters['maquinaId'] ?? '',
      ) ??
      0;

  _Seccion get _actual {
    final nombre = GoRouterState.of(context).pathParameters['seccion'];
    return _Seccion.values.where((s) => s.name == nombre).firstOrNull ??
        _Seccion.resumen;
  }

  void _ir(_Seccion seccion, {required bool compacto}) {
    final ruta = _rutaDe(_maquinaId, seccion);
    if (!compacto) {
      context.go(ruta);
      return;
    }
    if (seccion == _Seccion.resumen) {
      if (context.canPop()) {
        context.pop();
      } else {
        context.go(ruta);
      }
    } else if (_actual == _Seccion.resumen) {
      context.push(ruta);
    } else {
      context.replace(ruta);
    }
  }

  void _refrescar() {
    final id = _maquinaId;
    ref.invalidate(panelProvider);
    ref.invalidate(alertasProvider);
    ref.invalidate(parosProvider);
    ref.invalidate(planProvider(id));
    ref.invalidate(bitacoraProvider((maquinaId: id, tipo: null)));
    ref.invalidate(informeProvider(id));
  }

  Future<void> _cerrarParo(ParoItem paro, String maquinaNombre) async {
    final t = Textos.of(context);
    final fin = DateTime.now();
    final material = MaterialLocalizations.of(context);
    final confirmado = await mostrarConfirmacion(
      context,
      titulo: t.cerrarParoTitulo,
      resumen: [
        maquinaNombre,
        '${t.horaFin}: ${material.formatTimeOfDay(TimeOfDay.fromDateTime(fin))}',
      ],
      consecuencia: t.cerrarParoConsecuencia,
      confirmar: t.cerrarParo,
    );
    if (!confirmado || !mounted) return;
    setState(() => _cerrando = paro.id);
    try {
      await ref.read(parosProvider.notifier).cerrar(paro.id, fin);
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(t.errorCerrarParo)));
    } finally {
      if (mounted) setState(() => _cerrando = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final id = _maquinaId;
    final seccion = _actual;
    final panel = ref.watch(panelProvider);
    final maquinas = panel.value ?? const <MaquinaPanel>[];

    // El ancho que importa es el del CUERPO: el Cascarón ya restó el cajón (360) o el riel (80).
    // Con el ancho de pantalla, a 840 dp el maestro-detalle dejaba ~159 dp de detalle.
    return LayoutBuilder(builder: (context, limites) {
      final ancho = limites.maxWidth;
      final compacto = ancho < 600;
      final detalle = _detalle(context, t, id, seccion, panel, maquinas, compacto: compacto);

      // Maestro-detalle real en web/tablet ancha: la lista queda a la izquierda y
      // elegir otra máquina cambia el panel derecho sin salir del Hub.
      if (!cabenDosPaneles(ancho)) return detalle;
      return Row(
        children: [
          SizedBox(
            width: 320,
            child: _ListaMaestraDeMaquinas(
              maquinas: maquinas,
              seleccionada: id,
              alElegir: (m) => context.go('/maquinas/${m.id}'),
            ),
          ),
          const VerticalDivider(width: 1),
          Expanded(child: KeyedSubtree(key: const Key('detalle-del-hub'), child: detalle)),
        ],
      );
    });
  }

  Widget _detalle(
    BuildContext context,
    Textos t,
    int id,
    _Seccion seccion,
    AsyncValue<List<MaquinaPanel>> panel,
    List<MaquinaPanel> maquinas, {
    required bool compacto,
  }) {
    final maquina = maquinas.where((m) => m.id == id).firstOrNull;

    final cuerpo = switch (seccion) {
      _Seccion.resumen => _resumen(t, id, maquina, compacto: compacto),
      _Seccion.alertas => _alertas(t, id),
      _Seccion.paros => _paros(t, id, maquina?.nombre ?? '${t.maquina} $id', compacto: compacto),
      _Seccion.plan => _plan(t, id),
      _Seccion.historial => _historial(t, id),
      _Seccion.informe => _informe(t, id),
    };

    if (maquina == null && panel.hasValue) {
      return _MaquinaNoEncontrada(alVolver: () => context.go('/maquinas'));
    }

    return Column(
      children: [
        if (maquina != null)
          _Cabecera(maquina: maquina, alActualizar: _refrescar)
        else if (panel.hasError)
          Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: BannerDeEstado(
              tipo: TipoDeBanner.advertencia,
              mensaje: t.errorGuardar,
            ),
          )
        else
          const Padding(
            padding: EdgeInsets.all(Tokens.margenLateral),
            child: BloqueEsqueleto(alto: 120),
          ),
        if (maquina != null && (!compacto || seccion != _Seccion.resumen))
          _selector(t, seccion, compacto: compacto),
        Expanded(child: maquina == null ? const SizedBox.shrink() : cuerpo),
      ],
    );
  }

  Widget _selector(Textos t, _Seccion actual, {required bool compacto}) => SingleChildScrollView(
    scrollDirection: Axis.horizontal,
    padding: const EdgeInsets.symmetric(
      horizontal: Tokens.margenLateral,
      vertical: Tokens.e2,
    ),
    child: Row(
      children: [
        for (final s in _Seccion.values)
          Padding(
            padding: const EdgeInsets.only(right: Tokens.e2),
            child: ChoiceChip(
              avatar: Icon(s.icono, size: 18),
              label: Text(s.etiqueta(t)),
              selected: s == actual,
              onSelected: (_) => _ir(s, compacto: compacto),
            ),
          ),
      ],
    ),
  );

  // ── Resumen ───────────────────────────────────────────────────────────────

  Widget _resumen(Textos t, int id, MaquinaPanel? maquina, {required bool compacto}) {
    final alertasAsync = ref.watch(alertasProvider);
    final parosAsync = ref.watch(parosDeMaquinaProvider(id));
    final alertas = (alertasAsync.value ?? const <AlertaItem>[])
        .where((a) => a.maquinaId == id)
        .toList();
    final paros = parosAsync.value?.items ?? const <ParoItem>[];
    final abierto = paros.where((p) => p.fin == null).firstOrNull;
    final cerrados = paros.where((p) => p.fin != null).take(3).toList();
    final ultima = alertas.firstOrNull;
    final todoEnOrden = ultima == null && abierto == null;

    return ListView(
      padding: const EdgeInsets.fromLTRB(
        Tokens.margenLateral,
        0,
        Tokens.margenLateral,
        Tokens.margenLateral,
      ),
      children: [
        if (alertasAsync.hasError)
          _FilaDeError(
            t: t,
            alReintentar: () => ref.invalidate(alertasProvider),
          ),
        if (parosAsync.hasError)
          Padding(
            padding: const EdgeInsets.only(bottom: Tokens.e2),
            child: _FilaDeError(
              t: t,
              alReintentar: () => ref.invalidate(parosDeMaquinaProvider(id)),
            ),
          ),
        if (todoEnOrden)
          _TodoEnOrden(t: t)
        else if (ultima != null) ...[
          TarjetaDeAlerta(
            alerta: ultima,
            alTocar: () => context.push('/alertas/${ultima.id}'),
          ),
          const SizedBox(height: Tokens.e3),
        ],
        if (abierto != null) ...[
          TarjetaDeParo(
            paro: abierto,
            alCerrar: _cerrando == null
                ? () => _cerrarParo(
                    abierto,
                    maquina?.nombre ?? '${t.maquina} $id',
                  )
                : null,
          ),
          const SizedBox(height: Tokens.e3),
        ],
        if (todoEnOrden && cerrados.isNotEmpty) ...[
          Text(
            t.tituloHistorial,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: Tokens.e2),
          for (final p in cerrados) ...[
            TarjetaDeParo(paro: p),
            const SizedBox(height: Tokens.e3),
          ],
        ],
        const SizedBox(height: Tokens.e2),
        for (final s in _Seccion.values.where((s) => s != _Seccion.resumen))
          Padding(
            padding: const EdgeInsets.only(bottom: Tokens.e2),
            child: _AccesoASeccion(
              icono: s.icono,
              titulo: s.etiqueta(t),
              detalle: switch (s) {
                _Seccion.alertas when alertas.isNotEmpty => '${alertas.length}',
                _Seccion.paros when paros.isNotEmpty => '${paros.length}',
                _ => '',
              },
              alTocar: () => _ir(s, compacto: compacto),
            ),
          ),
      ],
    );
  }

  // ── Secciones ─────────────────────────────────────────────────────────────

  Widget _alertas(Textos t, int id) => PlantillaDeLista<List<AlertaItem>>(
    estado: estadoDesdeAsync(ref.watch(alertasProvider)),
    mensajeVacio: t.sinAlertas,
    iconoVacio: Icons.notification_important_outlined,
    alReintentar: () => ref.invalidate(alertasProvider),
    constructor: (alertas) {
      final propias = alertas.where((a) => a.maquinaId == id).toList();
      if (propias.isEmpty) {
        return EstadoVacio(
          icono: Icons.check_circle_outline,
          mensaje: '${t.hubTodoEnOrden}. ${t.hubTodoEnOrdenDetalle}',
        );
      }
      return Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: Column(
          children: [
            for (final a in propias)
              Padding(
                padding: const EdgeInsets.only(bottom: Tokens.e3),
                child: TarjetaDeAlerta(
                  alerta: a,
                  alTocar: () => context.push('/alertas/${a.id}'),
                ),
              ),
          ],
        ),
      );
    },
  );

  Widget _paros(Textos t, int id, String maquinaNombre, {required bool compacto}) {
    final async = ref.watch(parosDeMaquinaProvider(id));
    final pagina = async.value;
    return Column(children: [
      Expanded(
        child: ListaPerezosa<ParoItem>(
          estado: estadoDePaginaDeParos(async),
          mensajeVacio: t.sinParos,
          iconoVacio: Icons.build_circle_outlined,
          alReintentar: () => ref.invalidate(parosDeMaquinaProvider(id)),
          padding: const EdgeInsets.all(Tokens.margenLateral),
          itemBuilder: (context, p) => TarjetaDeParo(
            paro: p,
            alCerrar: p.fin == null && _cerrando == null ? () => _cerrarParo(p, maquinaNombre) : null,
          ),
        ),
      ),
      // La página se corta en 100: si hay más, se dice y se lleva al historial completo.
      if (pagina != null && pagina.hayMas)
        Padding(
          padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, 0, Tokens.margenLateral, Tokens.e3),
          child: BotonSecundario(
            texto: t.tituloHistorial,
            alPulsar: () => _ir(_Seccion.historial, compacto: compacto),
          ),
        ),
    ]);
  }

  Widget _plan(Textos t, int id) => PlantillaDeDetalle<PlanDeMantenimientoItem>(
    estado: estadoDesdeAsync(ref.watch(planProvider(id))),
    mensajeVacio: t.estadoSinConocimiento,
    iconoVacio: Icons.event_available_outlined,
    alReintentar: () => ref.invalidate(planProvider(id)),
    constructor: (plan) => Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          plan.maquina.isEmpty
              ? '${t.maquina} ${plan.maquinaId}'
              : plan.maquina,
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: Tokens.e2),
        Text(
          '${t.fechaCompraApp}: ${plan.fechaCompra ?? t.estadoSinFecha}',
          style: Theme.of(context).textTheme.bodyLarge,
        ),
        if (plan.esModoBasico)
          Text(t.modoBasicoBanner, style: Theme.of(context).textTheme.bodyMedium)
        else
          Text(
            '${t.nivelDeRiesgo}: ${plan.nivelDeRiesgo}',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        const SizedBox(height: Tokens.e4),
        if (plan.tareas.isEmpty)
          Text(
            t.estadoSinConocimiento,
            style: Theme.of(context).textTheme.bodyLarge,
          )
        else
          for (final tarea in plan.tareas)
            Padding(
              padding: const EdgeInsets.only(bottom: Tokens.e3),
              child: TarjetaDeTareaDeMantenimiento(tarea: tarea),
            ),
      ],
    ),
  );

  Widget _historial(Textos t, int id) =>
      PlantillaDeLista<List<EntradaBitacoraItem>>(
        estado: estadoDesdeAsync(
          ref.watch(bitacoraProvider((maquinaId: id, tipo: null))),
        ),
        mensajeVacio: t.sinBitacora,
        iconoVacio: Icons.history_toggle_off_outlined,
        alReintentar: () =>
            ref.invalidate(bitacoraProvider((maquinaId: id, tipo: null))),
        constructor: (entradas) => Padding(
          padding: const EdgeInsets.all(Tokens.margenLateral),
          child: Column(
            children: [
              for (final e in entradas)
                Padding(
                  padding: const EdgeInsets.only(bottom: Tokens.e3),
                  child: FilaDeBitacora(entrada: e),
                ),
            ],
          ),
        ),
      );

  Widget _informe(Textos t, int id) => PlantillaDeDetalle<String>(
    estado: estadoDesdeAsync(ref.watch(informeProvider(id))),
    mensajeVacio: t.sinInforme,
    iconoVacio: Icons.description_outlined,
    alReintentar: () => ref.invalidate(informeProvider(id)),
    constructor: (markdown) =>
        SelectableText(markdown, style: Theme.of(context).textTheme.bodyMedium),
  );
}

class _ListaMaestraDeMaquinas extends StatefulWidget {
  const _ListaMaestraDeMaquinas({required this.maquinas, required this.seleccionada, required this.alElegir});
  final List<MaquinaPanel> maquinas;
  final int seleccionada;
  final ValueChanged<MaquinaPanel> alElegir;

  @override
  State<_ListaMaestraDeMaquinas> createState() => _EstadoListaMaestra();
}

class _EstadoListaMaestra extends State<_ListaMaestraDeMaquinas> {
  final _busqueda = TextEditingController();

  @override
  void dispose() {
    _busqueda.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final filtro = _busqueda.text.trim().toLowerCase();
    final visibles = widget.maquinas.where((m) => m.nombre.toLowerCase().contains(filtro)).toList();
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.margenLateral, Tokens.margenLateral, Tokens.e2),
        child: TextField(
          controller: _busqueda,
          onChanged: (_) => setState(() {}),
          decoration: InputDecoration(labelText: t.buscarMaquina, prefixIcon: const Icon(Icons.search)),
        ),
      ),
      Expanded(
        child: visibles.isEmpty
            ? EstadoVacio(icono: Icons.precision_manufacturing_outlined, mensaje: t.ningunaMaquina)
            : ListView.builder(
                itemCount: visibles.length,
                itemBuilder: (_, i) {
                  final m = visibles[i];
                  return ListTile(
                    selected: m.id == widget.seleccionada,
                    leading: m.esModoBasico
                        ? const Icon(Icons.event_repeat)
                        : IconoDeRiesgo(nivel: nivelDeRiesgoDesde(m.nivelDeRiesgo)),
                    title: Text(m.nombre, maxLines: 1, overflow: TextOverflow.ellipsis),
                    subtitle: Text('${m.marca} ${m.modelo}'.trim(), maxLines: 1, overflow: TextOverflow.ellipsis),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => widget.alElegir(m),
                  );
                },
              ),
      ),
    ]);
  }
}

class _Cabecera extends StatelessWidget {
  const _Cabecera({required this.maquina, required this.alActualizar});
  final MaquinaPanel maquina;
  final VoidCallback alActualizar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final tema = Theme.of(context);
    final nivel = nivelDeRiesgoDesde(maquina.nivelDeRiesgo);
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        Tokens.margenLateral,
        Tokens.margenLateral,
        Tokens.margenLateral,
        0,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  maquina.nombre,
                  style: tema.textTheme.headlineSmall,
                ),
              ),
              IconButton(
                tooltip: t.actualizar,
                icon: const Icon(Icons.refresh_outlined),
                onPressed: alActualizar,
              ),
            ],
          ),
          if (maquina.marca.isNotEmpty || maquina.modelo.isNotEmpty)
            Text(
              '${maquina.marca} ${maquina.modelo}'.trim(),
              style: tema.textTheme.bodyMedium,
            ),
          const SizedBox(height: Tokens.e2),
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: Tokens.e2,
            runSpacing: Tokens.e1,
            children: [
              ChipDeEstado(estado: maquina.esModoBasico
                  ? EstadoDeDominio.modoBasico
                  : maquina.esMuda
                      ? EstadoDeDominio.maquinaMuda
                      : estadoDeRiesgo(nivel)),
              Text(
                maquina.esModoBasico
                    ? t.modoBasicoBanner
                    : maquina.puntaje == null
                        ? t.hubSinPuntaje
                        : t.puntajeContraUmbral(
                            maquina.puntaje!.toStringAsFixed(2),
                            maquina.umbral.toStringAsFixed(2),
                          ),
                style: tema.textTheme.bodyMedium,
              ),
            ],
          ),
          // DT-86: la antigüedad real solo existe en Modo Predictivo; en Básico no hay lecturas.
          if (!maquina.esModoBasico && maquina.ultimaLectura != null) ...[
            const SizedBox(height: Tokens.e1),
            AntiguedadDeLectura(marca: maquina.ultimaLectura!),
          ],
          // ND-03: la calidad del día es una cifra neutra; sin rechazos se dice.
          if (maquina.calidad != null) ...[
            const SizedBox(height: Tokens.e1),
            Text(maquina.calidad!.rechazadas == 0
                ? t.sinRechazos
                : t.rechazoDelDia((maquina.calidad!.porcentajeRechazo * 100).round(),
                    maquina.calidad!.motivos.isEmpty ? '' : maquina.calidad!.motivos.first.motivo)),
          ],
          if (!maquina.esModoBasico && maquina.puntaje != null) ...[
            const SizedBox(height: Tokens.e2),
            BarraDeRiesgo(
              puntaje: maquina.puntaje!,
              umbral: maquina.umbral,
              nivel: nivel,
            ),
          ],
          const SizedBox(height: Tokens.e2),
          Text(
            t.hubRiesgoExplicacion,
            style: tema.textTheme.bodyMedium?.copyWith(
              color: tema.colorScheme.onSurfaceVariant,
            ),
          ),
        ],
      ),
    );
  }
}

class _AccesoASeccion extends StatelessWidget {
  const _AccesoASeccion({
    required this.icono,
    required this.titulo,
    required this.detalle,
    required this.alTocar,
  });
  final IconData icono;
  final String titulo, detalle;
  final VoidCallback alTocar;

  @override
  Widget build(BuildContext context) => Card(
    child: ListTile(
      leading: Icon(icono),
      title: Text(titulo),
      subtitle: detalle.isEmpty ? null : Text(detalle),
      trailing: const Icon(Icons.chevron_right),
      onTap: alTocar,
    ),
  );
}

class _TodoEnOrden extends StatelessWidget {
  const _TodoEnOrden({required this.t});
  final Textos t;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Tokens.e4),
      decoration: BoxDecoration(
        color: esquema.surfaceContainerLowest,
        border: Border.all(color: esquema.outline),
        borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.check_circle_outline, color: esquema.primary),
              const SizedBox(width: Tokens.e2),
              Expanded(
                child: Text(
                  t.hubTodoEnOrden,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
            ],
          ),
          const SizedBox(height: Tokens.e2),
          Text(
            t.hubTodoEnOrdenDetalle,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      ),
    );
  }
}

class _FilaDeError extends StatelessWidget {
  const _FilaDeError({required this.t, required this.alReintentar});
  final Textos t;
  final VoidCallback alReintentar;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: Tokens.e2),
    child: Row(
      children: [
        const Icon(Icons.error_outline, size: 18),
        const SizedBox(width: Tokens.e1),
        Expanded(
          child: Text(
            t.errorGuardar,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ),
        TextButton(onPressed: alReintentar, child: Text(t.reintentar)),
      ],
    ),
  );
}

class _MaquinaNoEncontrada extends StatelessWidget {
  const _MaquinaNoEncontrada({required this.alVolver});
  final VoidCallback alVolver;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Padding(
      padding: const EdgeInsets.all(Tokens.margenLateral),
      child: EstadoVacio(
        icono: Icons.precision_manufacturing_outlined,
        mensaje: t.hubMaquinaNoEncontrada,
        accion: t.volver,
        alAccionar: alVolver,
      ),
    );
  }
}
