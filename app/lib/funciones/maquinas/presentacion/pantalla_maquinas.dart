import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../hoy/datos/hoy_providers.dart';
import '../../../nucleo/datos/modelos.dart';
import '../datos/maquinas_providers.dart';
import '../../../ui/atomos/validaciones.dart';

/// P2 · Máquinas y nivel de riesgo (DESIGN §8). Cada fila es una tarjeta con el chip único del glosario.
/// RF-04: solo R-04 ve el alta. La guarda de la UI oculta; el servidor vuelve a decidir el POST.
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
  final _costoHora = TextEditingController();
  final _umbral = TextEditingController();
  final _busqueda = TextEditingController();
  String? _filtro;

  @override
  void dispose() {
    for (final c in [_nombre, _numeroSerie, _marca, _modelo, _fechaCompra, _costoHora, _umbral, _busqueda]) {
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

    final fecha = _fechaCompra.text.trim();
    if (fecha.isEmpty) {
      _errores[t.fechaCompra] = t.campoRequerido(t.fechaCompra);
    } else if (!esFechaValida(fecha)) {
      _errores[t.fechaCompra] = t.fechaInvalida;
    }

    if (_costoHora.text.trim().isNotEmpty && leerMonto(_costoHora.text) == null) _errores[t.costoPorHora] = t.costoInvalido;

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
      await ref.read(crearMaquinaProvider)(
            nombre: _nombre.text.trim(),
            numeroSerie: _numeroSerie.text.trim(),
            marca: _marca.text.trim(),
            modelo: _modelo.text.trim(),
            fechaCompra: _fechaCompra.text.trim(),
            costoHoraParo: leerMonto(_costoHora.text),
            umbral: double.tryParse(_umbral.text.trim().replaceAll(',', '.')),
          );
      if (!mounted) return;
      ref.invalidate(panelProvider);
      for (final c in [_nombre, _numeroSerie, _marca, _modelo, _fechaCompra, _costoHora, _umbral]) {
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
    final consulta = _busqueda.text.trim().toLowerCase();
    // La cola de Hoy ya dice qué máquina está detenida o con alerta.
    final cola = ref.watch(hoyProvider).value;
    final pendientes = [
      if (cola != null)
        for (final g in [cola.decision, cola.operacion, cola.mantenimiento, cola.analisis]) ...g.items,
    ];
    final detenidas = {for (final x in pendientes) if (x.tipo == 'paro' && x.estado == 'abierto') x.maquinaId};
    final conAlerta = {for (final x in pendientes) if (x.tipo == 'alerta') x.maquinaId};
    if (_formulario) {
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
          CampoDeTexto(etiqueta: t.costoPorHora, controlador: _costoHora, error: _errores[t.costoPorHora], ayuda: t.costoPorHoraAyuda, teclado: const TextInputType.numberWithOptions(decimal: true), habilitado: !_enviando),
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
            // Primero lo detenido, luego el riesgo; sin dato va antes que bajo: no se sabe.
            int urgencia(MaquinaPanel m) => detenidas.contains(m.id)
                ? 0
                : m.esModoBasico
                    ? 5
                    : switch (m.nivelDeRiesgo) { 'alto' => 1, 'medio' => 2, 'bajo' => 4, _ => 3 };
            visibles.sort((a, b) => urgencia(a) != urgencia(b) ? urgencia(a) - urgencia(b) : a.nombre.compareTo(b.nombre));
            return Padding(
              padding: const EdgeInsets.all(Tokens.margenLateral),
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                LayoutBuilder(builder: (context, limites) {
                  // Con la letra grande caben menos columnas, nunca texto cortado.
                  final escala = MediaQuery.textScalerOf(context).scale(16) / 16;
                  final columnas = (limites.maxWidth / (170 * escala)).floor().clamp(1, 4);
                  final ancho = (limites.maxWidth - (columnas - 1) * Tokens.e3) / columnas;
                  return Wrap(spacing: Tokens.e3, runSpacing: Tokens.e3, children: [
                    for (final maquina in visibles)
                      SizedBox(
                        width: ancho,
                        child: TarjetaDeMaquina(
                          maquina: maquina,
                          pendiente: detenidas.contains(maquina.id)
                              ? t.maquinaDetenida
                              : conAlerta.contains(maquina.id)
                                  ? t.maquinaConAlerta
                                  : '',
                          detenida: detenidas.contains(maquina.id),
                          alTocar: () => context.push('/maquinas/${maquina.id}'),
                          alVerPlan: maquina.esModoBasico ? () => context.push('/plan-mantenimiento/${maquina.id}') : null,
                        ),
                      ),
                  ]);
                }),
                // La explicación va después: primero las máquinas.
                if (visibles.any((m) => m.esModoBasico)) ...[
                  const SizedBox(height: Tokens.e3),
                  BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: t.modoBasicoBanner),
                ],
              ]),
            );
          },
        ),
      ),
      BarraDeAccion(
        child: BotonPrincipal(texto: t.registrarMaquina, alPulsar: () => setState(() => _formulario = true)),
      ),
    ]);
  }
}
