import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/plantillas/plantillas.dart';

final catalogoComponentesProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).componentes());
final catalogoRepuestosProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).repuestos());

/// RF-26 a RF-29: pestaña de R-01 para consultar, crear, editar y desactivar el catálogo.
/// La interfaz oculta; el servidor vuelve a decidir el rol en cada petición (RNF-03).
class PantallaAdministrar extends ConsumerStatefulWidget {
  const PantallaAdministrar({super.key});

  @override
  ConsumerState<PantallaAdministrar> createState() => _EstadoAdministrar();
}

class _EstadoAdministrar extends ConsumerState<PantallaAdministrar> {
  int _pestana = 0;
  bool _formulario = false;
  bool _enviando = false;
  int? _editando;
  final _nombre = TextEditingController();
  final _tipo = TextEditingController();
  final _fuente = TextEditingController();

  @override
  void dispose() {
    _nombre.dispose();
    _tipo.dispose();
    _fuente.dispose();
    super.dispose();
  }

  bool get _esRepuesto => _pestana == 1;

  void _abrirFormulario([ComponenteItem? item]) {
    _editando = item?.id;
    _nombre.text = item?.nombre ?? '';
    _tipo.text = item?.tipo ?? '';
    _fuente.text = item?.fuente ?? '';
    setState(() => _formulario = true);
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    if (_nombre.text.trim().isEmpty) return;
    setState(() => _enviando = true);
    final repo = ref.read(repositorioApiProvider);
    try {
      if (_esRepuesto) {
        if (_editando == null) {
          await repo.crearRepuesto(nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        } else {
          await repo.editarRepuesto(_editando!, nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        }
        ref.invalidate(catalogoRepuestosProvider);
      } else {
        if (_editando == null) {
          await repo.crearComponente(nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        } else {
          await repo.editarComponente(_editando!, nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim());
        }
        ref.invalidate(catalogoComponentesProvider);
      }
      if (!mounted) return;
      setState(() {
        _formulario = false;
        _enviando = false;
        _editando = null;
      });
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

  Future<void> _desactivar(int id) async {
    final repo = ref.read(repositorioApiProvider);
    if (_esRepuesto) {
      await repo.desactivarRepuesto(id);
      ref.invalidate(catalogoRepuestosProvider);
    } else {
      await repo.desactivarComponente(id);
      ref.invalidate(catalogoComponentesProvider);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    if (_formulario) {
      return PlantillaDeFormulario(
        enviando: _enviando,
        accion: t.crearComponente,
        alEnviar: _guardar,
        alCancelar: () => setState(() => _formulario = false),
        campos: [
          CampoDeTexto(etiqueta: t.nombreComponente, controlador: _nombre, habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.tipo, controlador: _tipo, habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.fuente, controlador: _fuente, habilitado: !_enviando),
        ],
      );
    }

    final async = ref.watch(_esRepuesto ? catalogoRepuestosProvider : catalogoComponentesProvider);
    return Column(children: [
      Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: SegmentedButton<int>(
          segments: [
            ButtonSegment(value: 0, label: Text(t.tituloComponentes), icon: const Icon(Icons.settings_outlined)),
            ButtonSegment(value: 1, label: Text(t.tituloRepuestos), icon: const Icon(Icons.inventory_2_outlined)),
          ],
          selected: {_pestana},
          onSelectionChanged: (s) => setState(() => _pestana = s.first),
        ),
      ),
      Expanded(
        child: PlantillaDeLista(
          estado: estadoDesdeAsync(async),
          mensajeVacio: t.sinComponentes,
          iconoVacio: Icons.settings_outlined,
          alReintentar: () => ref.invalidate(_esRepuesto ? catalogoRepuestosProvider : catalogoComponentesProvider),
          constructor: (items) => Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(children: [
              for (final item in items)
                Padding(
                  padding: const EdgeInsets.only(bottom: Tokens.e3),
                  child: Card(
                    child: ListTile(
                      title: Text(item.nombre),
                      subtitle: Text('${item.tipo} · ${item.fuente.isEmpty ? '—' : item.fuente}'),
                      trailing: item.activo
                          ? Row(mainAxisSize: MainAxisSize.min, children: [
                              IconButton(tooltip: t.editar, icon: const Icon(Icons.edit_outlined), onPressed: () => _abrirFormulario(item)),
                              IconButton(tooltip: t.desactivarComponente, icon: const Icon(Icons.block_outlined), onPressed: () => _desactivar(item.id)),
                            ])
                          : ChipDeEstado(estado: EstadoDeDominio.rechazado),
                    ),
                  ),
                ),
            ]),
          ),
        ),
      ),
      SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.margenLateral),
          child: BotonPrincipal(texto: t.crearComponente, alPulsar: () => _abrirFormulario()),
        ),
      ),
    ]);
  }
}
