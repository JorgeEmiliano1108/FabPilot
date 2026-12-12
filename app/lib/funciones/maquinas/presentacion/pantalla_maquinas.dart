import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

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
import '../datos/maquinas_providers.dart';

/// P2 · Máquinas y nivel de riesgo (DESIGN §8). Cada fila es una tarjeta con el chip único del glosario.
/// RF-04: solo R-01 ve el alta. La guarda de la UI oculta; el servidor vuelve a decidir el POST.
class PantallaMaquinas extends ConsumerStatefulWidget {
  const PantallaMaquinas({super.key});

  @override
  ConsumerState<PantallaMaquinas> createState() => _EstadoMaquinas();
}

class _EstadoMaquinas extends ConsumerState<PantallaMaquinas> {
  bool _formulario = false;
  bool _enviando = false;
  String? _errorGeneral;
  final _errores = <String, String>{};
  final _nombre = TextEditingController();
  final _numeroSerie = TextEditingController();
  final _marca = TextEditingController();
  final _modelo = TextEditingController();
  final _fechaCompra = TextEditingController();
  final _umbral = TextEditingController();
  final _busqueda = TextEditingController();
  String? _filtro;

  @override
  void dispose() {
    for (final c in [_nombre, _numeroSerie, _marca, _modelo, _fechaCompra, _umbral, _busqueda]) {
      c.dispose();
    }
    super.dispose();
  }

  /// Validación en cliente: ningún campo se envía al servidor con formato inválido.
  bool _validar(Textos t) {
    _errores.clear();
    void requerido(String campo, String valor) {
      if (valor.trim().isEmpty) _errores[campo] = t.campoRequerido(campo);
    }
    requerido(t.nombre, _nombre.text);
    requerido(t.numeroSerie, _numeroSerie.text);
    requerido(t.marca, _marca.text);
    requerido(t.modelo, _modelo.text);

    final fecha = _fechaCompra.text.trim();
    if (fecha.isEmpty) {
      _errores[t.fechaCompra] = t.campoRequerido(t.fechaCompra);
    } else if (!RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(fecha) || DateTime.tryParse(fecha) == null) {
      _errores[t.fechaCompra] = t.fechaInvalida;
    }

    final umbralTexto = _umbral.text.trim();
    if (umbralTexto.isNotEmpty) {
      final umbral = double.tryParse(umbralTexto.replaceAll(',', '.'));
      if (umbral == null || umbral < 0 || umbral > 1) _errores[t.umbral] = t.umbralInvalido;
    }
    return _errores.isEmpty;
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    if (!_validar(t)) {
      setState(() {});
      return;
    }
    final contexto = context;
    setState(() {
      _enviando = true;
      _errorGeneral = null;
    });
    try {
      await ref.read(repositorioApiProvider).crearMaquina(
            nombre: _nombre.text.trim(),
            numeroSerie: _numeroSerie.text.trim(),
            marca: _marca.text.trim(),
            modelo: _modelo.text.trim(),
            fechaCompra: _fechaCompra.text.trim(),
            umbral: double.tryParse(_umbral.text.trim().replaceAll(',', '.')),
          );
      if (!mounted) return;
      ref.invalidate(panelProvider);
      for (final c in [_nombre, _numeroSerie, _marca, _modelo, _fechaCompra, _umbral]) {
        c.clear();
      }
      _errores.clear();
      setState(() {
        _formulario = false;
        _enviando = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
    } catch (e) {
      if (!mounted || !contexto.mounted) return;
      final detalle = e is ErrorDelServidor && e.detalle.isNotEmpty ? e.detalle : t.errorGuardar;
      setState(() {
        _enviando = false;
        _errorGeneral = detalle;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esAdmin = ref.watch(sesionProvider).rol == Rol.r01;
    final consulta = _busqueda.text.trim().toLowerCase();
    if (esAdmin && _formulario) {
      return PlantillaDeFormulario(
        enviando: _enviando,
        error: _errorGeneral,
        accion: t.registrarMaquina,
        alEnviar: _guardar,
        alCancelar: () => setState(() {
          _formulario = false;
          _errorGeneral = null;
          _errores.clear();
        }),
        campos: [
          CampoDeTexto(etiqueta: t.nombre, controlador: _nombre, error: _errores[t.nombre], habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.numeroSerie, controlador: _numeroSerie, error: _errores[t.numeroSerie], habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.marca, controlador: _marca, error: _errores[t.marca], habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.modelo, controlador: _modelo, error: _errores[t.modelo], habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.fechaCompra, controlador: _fechaCompra, error: _errores[t.fechaCompra], ayuda: t.fechaCompraAyuda, habilitado: !_enviando),
          CampoDeTexto(etiqueta: t.umbral, controlador: _umbral, error: _errores[t.umbral], ayuda: t.umbralAyuda, teclado: TextInputType.numberWithOptions(decimal: true), habilitado: !_enviando),        ],
      );
    }
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(Tokens.margenLateral, Tokens.margenLateral, Tokens.margenLateral, 0),
        child: Row(children: [
          Expanded(
            child: CampoDeTexto(
              etiqueta: t.buscarMaquina,
              controlador: _busqueda,
              alCambiar: (_) => setState(() {}),
            ),
          ),
          const SizedBox(width: Tokens.e2),
          IconButton(
            tooltip: t.actualizar,
            icon: const Icon(Icons.refresh_outlined),
            onPressed: () => ref.invalidate(panelProvider),
          ),
        ]),
      ),
      SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral, vertical: Tokens.e2),
        child: Row(children: [
          for (final (valor, etiqueta) in [
            (null, t.todos), ('alto', t.riesgoAlto), ('medio', t.riesgoMedio),
            ('bajo', t.riesgoBajo), ('sin_dato', t.sinDato),
          ])
            Padding(
              padding: const EdgeInsets.only(right: Tokens.e2),
              child: ChoiceChip(
                label: Text(etiqueta),
                selected: _filtro == valor,
                onSelected: (_) => setState(() => _filtro = valor),
              ),
            ),
        ]),
      ),
      Expanded(
        child: PlantillaDeLista(
          estado: estadoDesdeAsync(ref.watch(panelProvider)),
          mensajeVacio: t.sinMaquinas,
          iconoVacio: Icons.precision_manufacturing_outlined,
          alReintentar: () => ref.invalidate(panelProvider),
          constructor: (maquinas) {
            final visibles = maquinas.where((m) {
              final coincideTexto = consulta.isEmpty || m.nombre.toLowerCase().contains(consulta);
              final coincideNivel = _filtro == null || m.nivelDeRiesgo == _filtro;
              return coincideTexto && coincideNivel;
            }).toList();
            if (visibles.isEmpty) {
              return EstadoVacio(
                icono: Icons.search_off,
                mensaje: t.ningunaMaquina,
                accion: t.limpiarFiltros,
                alAccionar: () => setState(() {
                  _busqueda.clear();
                  _filtro = null;
                }),
              );
            }
            return Padding(
              padding: const EdgeInsets.all(Tokens.margenLateral),
              child: Column(children: [
                if (visibles.any((m) => m.esModoBasico)) ...[
                  BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: t.modoBasicoBanner),
                  const SizedBox(height: Tokens.e3),
                ],
                for (final maquina in visibles)
                  Padding(
                    padding: const EdgeInsets.only(bottom: Tokens.e3),
                    child: TarjetaDeMaquina(
                      maquina: maquina,
                      alTocar: () => context.push('/maquinas/${maquina.id}'),
                      alVerPlan: () => context.push('/plan-mantenimiento/${maquina.id}'),
                    ),
                  ),
              ]),
            );
          },
        ),
      ),
      if (esAdmin)
        SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: BotonPrincipal(texto: t.registrarMaquina, alPulsar: () => setState(() => _formulario = true)),
          ),
        ),
    ]);
  }
}
