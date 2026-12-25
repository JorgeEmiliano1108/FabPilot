import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../buzon/presentacion/buzon_recibido.dart';
import '../../../nucleo/datos/modelos.dart';
import '../datos/panel_providers.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/tarjetas.dart';
import '../../../ui/plantillas/plantillas.dart';
import 'alta_de_plataforma.dart';
import 'cuentas_del_panel.dart';
import 'logs_del_sistema.dart';

/// R-05: panel operativo del Administrador (ADR 0042). Solo salud, bitácoras y altas.
class PantallaPanel extends ConsumerStatefulWidget {
  const PantallaPanel({super.key});

  @override
  ConsumerState<PantallaPanel> createState() => _EstadoPanel();
}

class _EstadoPanel extends ConsumerState<PantallaPanel> {
  int _pestana = 0;

  IconData _icono(String estado) => switch (estado) {
        'operativo' => Icons.check_circle_outline,
        'degradado' => Icons.warning_amber_outlined,
        _ => Icons.help_outline,
      };

  String _etiqueta(Textos t, String estado) => switch (estado) {
        'operativo' => t.operativo,
        'degradado' => t.degradado,
        _ => t.estadoSinDatos,
      };

  Future<void> _comprobar(String nombre) async {
    final t = Textos.of(context);
    try {
      await ref.read(accionesDelPanelProvider).comprobarComponente(nombre);
      if (!mounted) return;
      ref.invalidate(componentesPlataformaProvider);
      ref.invalidate(eventosPlataformaProvider);
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Column(children: [
      Align(
        alignment: Alignment.centerRight,
        child: Padding(
          padding: const EdgeInsets.only(right: Tokens.margenLateral, top: Tokens.e2),
          child: IconButton(
            tooltip: t.interfazTecnico,
            icon: const Icon(Icons.visibility_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const PantallaInterfazTecnico())),
          ),
        ),
      ),
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral),
        // Se envuelve en varias líneas en vez de esconderse tras un scroll horizontal:
        // a 412 dp y con texto al 200 % todas las secciones siguen siendo alcanzables.
        child: Wrap(spacing: Tokens.e2, runSpacing: Tokens.e1, children: [
          for (final (indice, etiqueta, icono) in [
            (0, t.estadoComponentesCompacto, Icons.monitor_heart_outlined),
            (5, t.logs, Icons.article_outlined),
            (1, t.tituloBitacora, Icons.list_alt_outlined),
            (3, t.eventos, Icons.event_note_outlined),
            (4, t.ejecuciones, Icons.timeline_outlined),
            (6, t.buzon, Icons.inbox_outlined),
            (7, t.usuarios, Icons.people_outline),
            (2, t.altas, Icons.add_circle_outline),
          ])
            ChoiceChip(
              avatar: Icon(icono, size: 18),
              label: Text(etiqueta),
              selected: _pestana == indice,
              onSelected: (_) => setState(() => _pestana = indice),
            ),
        ]),
      ),
      Expanded(child: switch (_pestana) {
        0 => PlantillaDeLista(
            estado: estadoDesdeAsync(ref.watch(componentesPlataformaProvider)),
            mensajeVacio: t.sinComponentes, iconoVacio: Icons.monitor_heart_outlined,
            alReintentar: () => ref.invalidate(componentesPlataformaProvider),
            constructor: (items) => Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: Column(children: [
              for (final c in items) ListTile(
                leading: Icon(_icono(c.estado)), title: Text(c.nombre),
                subtitle: Text('${_etiqueta(t, c.estado)} · ${c.detalle}'),
                trailing: IconButton(tooltip: t.comprobar, icon: const Icon(Icons.refresh_outlined),
                  onPressed: () => _comprobar(c.nombre)),
              ),
            ]))),
        1 => PlantillaDeLista(
            estado: estadoDesdeAsync(ref.watch(bitacoraPlataformaProvider)),
            mensajeVacio: t.sinBitacora, iconoVacio: Icons.list_alt_outlined,
            alReintentar: () => ref.invalidate(bitacoraPlataformaProvider),
            constructor: (items) => Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: Column(children: [
              for (final e in items) ListTile(title: Text(e.accion), subtitle: Text('${e.referencia} · ${e.actor} · ${fechaHoraLocal(context, e.creado)}')),
            ]))),
        3 => PlantillaDeLista(
            estado: estadoDesdeAsync(ref.watch(eventosPlataformaProvider)),
            mensajeVacio: t.sinEventos, iconoVacio: Icons.event_note_outlined,
            alReintentar: () => ref.invalidate(eventosPlataformaProvider),
            constructor: (items) => Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: Column(children: [
              for (final e in items) ListTile(title: Text(e.mensaje), subtitle: Text('${e.componente} · ${fechaHoraLocal(context, e.creado)}')),
            ]))),
        4 => PlantillaDeLista(
            estado: estadoDesdeAsync(ref.watch(trazasAsistenteProvider)),
            mensajeVacio: t.sinTrazas, iconoVacio: Icons.timeline_outlined,
            alReintentar: () => ref.invalidate(trazasAsistenteProvider),
            constructor: (items) => Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: Column(children: [
              for (final traza in items) ListTile(
                title: Text(traza.estado),
                subtitle: Text('${traza.evidencias} evidencias · ${fechaHoraLocal(context, traza.creado)}'),
              ),
            ]))),
        5 => const LogsDelSistema(),
        6 => const BuzonRecibido(),
        2 => const AltaDePlataforma(),
        7 => const CuentasDelPanel(),
        _ => const SizedBox.shrink(),
      }),
    ]);
  }
}

/// Vista de ejemplo del técnico: no emite token R-04 y no ejecuta acciones.
class PantallaInterfazTecnico extends StatelessWidget {
  const PantallaInterfazTecnico({super.key});

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final ejemplo = [
      ParoItem(id: 1, maquinaId: 7, inicio: DateTime.utc(2026, 11, 30, 10), fin: null,
          tipo: 'no_planificado', causa: 'Ruido en husillo'),
    ];
    return Scaffold(
      appBar: AppBar(title: Text(t.interfazTecnico), leading: BackButton(onPressed: () => Navigator.of(context).pop())),
      body: Column(children: [
        Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: Text(t.datosDeEjemplo)),
        Expanded(child: Padding(padding: const EdgeInsets.all(Tokens.margenLateral),
          child: Column(children: [for (final p in ejemplo) TarjetaDeParo(paro: p)]))),
        SafeArea(top: false, child: Padding(padding: const EdgeInsets.all(Tokens.margenLateral),
          child: BotonPrincipal(texto: t.volverAlPanel, alPulsar: () => Navigator.of(context).pop()))),
      ]),
    );
  }
}
