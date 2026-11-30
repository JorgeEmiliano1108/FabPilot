import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/tarjetas.dart';
import '../../../ui/plantillas/plantillas.dart';

final componentesPlataformaProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).componentesDeLaPlataforma());
final bitacoraPlataformaProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).bitacoraDeLaPlataforma());

/// R-05: panel operativo del Vigilante (ADR 0042). Solo salud, bitácoras y altas.
class PantallaPanel extends ConsumerStatefulWidget {
  const PantallaPanel({super.key});

  @override
  ConsumerState<PantallaPanel> createState() => _EstadoPanel();
}

class _EstadoPanel extends ConsumerState<PantallaPanel> {
  int _pestana = 0;
  int _alta = 0;
  bool _enviando = false;
  final _campos = List.generate(4, (_) => TextEditingController());

  @override
  void dispose() {
    for (final c in _campos) {
      c.dispose();
    }
    super.dispose();
  }

  IconData _icono(String estado) => switch (estado) {
        'operativo' => Icons.check_circle_outline,
        'degradado' => Icons.warning_amber_outlined,
        _ => Icons.error_outline,
      };

  Future<void> _guardar() async {
    final t = Textos.of(context);
    setState(() => _enviando = true);
    final repo = ref.read(repositorioApiProvider);
    try {
      switch (_alta) {
        case 0:
          await repo.crearPyme(nombre: _campos[0].text.trim(), limiteMonto: _campos[1].text.trim());
        case 1:
          await repo.crearUsuarioPlataforma(email: _campos[0].text.trim(), password: _campos[1].text,
              nombre: _campos[2].text.trim(), rol: _campos[3].text.trim());
        case 2:
          await repo.crearMaquinaPlataforma(pyme: int.tryParse(_campos[0].text.trim()) ?? 0,
              nombre: _campos[1].text.trim(), umbral: _campos[2].text.trim());
      }
      ref.invalidate(bitacoraPlataformaProvider);
      if (!mounted) return;
      setState(() {
        _enviando = false;
        for (final campo in _campos) {
          campo.clear();
        }
      });
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      setState(() => _enviando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }

  List<Widget> _camposDelAlta(Textos t) {
    final etiquetas = switch (_alta) {
      0 => [t.nombreComponente, 'Límite de monto'],
      1 => ['Correo electrónico', 'Contraseña', t.nombreComponente, 'Rol'],
      _ => ['PYME', t.nombreComponente, 'Umbral'],
    };
    return [for (var i = 0; i < etiquetas.length; i++)
      CampoDeTexto(etiqueta: etiquetas[i], controlador: _campos[i], habilitado: !_enviando)];
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Column(children: [
      Row(children: [
        Expanded(child: Padding(padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Text(t.tituloPanel, style: Theme.of(context).textTheme.titleLarge))),
        IconButton(tooltip: t.interfazTecnico, icon: const Icon(Icons.visibility_outlined),
          onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const PantallaInterfazTecnico()))),
      ]),
      Padding(padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral),
        child: SegmentedButton<int>(segments: [
          ButtonSegment(value: 0, label: Text(t.estadoComponentesCompacto), icon: const Icon(Icons.monitor_heart_outlined)),
          ButtonSegment(value: 1, label: Text(t.tituloBitacora), icon: const Icon(Icons.list_alt_outlined)),
          ButtonSegment(value: 2, label: Text(t.altas), icon: const Icon(Icons.add_circle_outline)),
        ], selected: {_pestana}, onSelectionChanged: (s) => setState(() => _pestana = s.first))),
      Expanded(child: switch (_pestana) {
        0 => PlantillaDeLista(
            estado: estadoDesdeAsync(ref.watch(componentesPlataformaProvider)),
            mensajeVacio: t.sinComponentes, iconoVacio: Icons.monitor_heart_outlined,
            alReintentar: () => ref.invalidate(componentesPlataformaProvider),
            constructor: (items) => Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: Column(children: [
              for (final c in items) ListTile(
                leading: Icon(_icono(c.estado)), title: Text(c.nombre),
                subtitle: Text('${c.estado} · ${c.detalle}'),
              ),
            ]))),
        1 => PlantillaDeLista(
            estado: estadoDesdeAsync(ref.watch(bitacoraPlataformaProvider)),
            mensajeVacio: t.sinBitacora, iconoVacio: Icons.list_alt_outlined,
            alReintentar: () => ref.invalidate(bitacoraPlataformaProvider),
            constructor: (items) => Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: Column(children: [
              for (final e in items) ListTile(title: Text(e.accion), subtitle: Text('${e.referencia} · ${e.actor} · ${e.creado}')),
            ]))),
        _ => PlantillaDeFormulario(
            enviando: _enviando,
            accion: t.crearComponente,
            alEnviar: _guardar,
            alCancelar: () => setState(() => _alta = 0),
            campos: [
              DropdownButtonFormField<int>(initialValue: _alta,
                items: [0, 1, 2].map((v) => DropdownMenuItem(value: v,
                  child: Text(switch (v) { 0 => t.nuevaPyme, 1 => t.nuevoUsuario, _ => t.nuevaMaquina }))).toList(),
                onChanged: _enviando ? null : (v) => setState(() => _alta = v ?? 0)),
              ..._camposDelAlta(t),
            ]),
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
