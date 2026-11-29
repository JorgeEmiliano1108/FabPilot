import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';

final componentesProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).componentes());

/// RF-23 / ADR 0034: catálogo de la PYME. R-01 crea y desactiva; R-04 solo consulta.
class PantallaComponentes extends ConsumerStatefulWidget {
  const PantallaComponentes({super.key});

  @override
  ConsumerState<PantallaComponentes> createState() => _EstadoComponentes();
}

class _EstadoComponentes extends ConsumerState<PantallaComponentes> {
  bool _formulario = false;
  bool _enviando = false;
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

  Future<void> _guardar() async {
    final t = Textos.of(context);
    if (_nombre.text.trim().isEmpty || _tipo.text.trim().isEmpty) return;
    setState(() => _enviando = true);
    try {
      await ref.read(repositorioApiProvider).crearComponente(
            nombre: _nombre.text.trim(), tipo: _tipo.text.trim(), fuente: _fuente.text.trim(),
          );
      if (!mounted) return;
      ref.invalidate(componentesProvider);
      _nombre.clear();
      _tipo.clear();
      _fuente.clear();
      setState(() {
        _enviando = false;
        _formulario = false;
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

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esAdmin = ref.watch(sesionProvider).rol == Rol.r01;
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
    return Column(children: [
      Expanded(
        child: PlantillaDeLista(
          estado: estadoDesdeAsync(ref.watch(componentesProvider)),
          mensajeVacio: t.sinComponentes,
          iconoVacio: Icons.settings_outlined,
          alReintentar: () => ref.invalidate(componentesProvider),
          constructor: (componentes) => Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: Column(children: [
              for (final c in componentes)
                Padding(
                  padding: const EdgeInsets.only(bottom: Tokens.e3),
                  child: TarjetaDeComponente(
                    componente: c,
                    alDesactivar: esAdmin ? () async {
                      await ref.read(repositorioApiProvider).desactivarComponente(c.id);
                      if (mounted) ref.invalidate(componentesProvider);
                    } : null,
                  ),
                ),
            ]),
          ),
        ),
      ),
      if (esAdmin)
        SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: BotonPrincipal(texto: t.crearComponente, alPulsar: () => setState(() => _formulario = true)),
          ),
        ),
    ]);
  }
}
