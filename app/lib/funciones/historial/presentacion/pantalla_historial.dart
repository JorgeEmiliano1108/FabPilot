import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../datos/historial_providers.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../../paros/datos/paros_notifier.dart';

/// RF-21: el servidor filtra por Máquina y corta en 100 (DT-64). La pantalla acumula páginas
/// con «Cargar más» y dice cuántas se ven del total; nunca muestra una página como si fuera todo.
class PantallaHistorial extends ConsumerStatefulWidget {
  const PantallaHistorial({super.key, this.maquinaId});

  /// La Máquina desde la que se abrió, si se llegó desde su pantalla.
  final int? maquinaId;

  @override
  ConsumerState<PantallaHistorial> createState() => _EstadoHistorial();
}

class _EstadoHistorial extends ConsumerState<PantallaHistorial> {
  late int? _maquinaId = widget.maquinaId;
  String? _maquinaNombre;

  /// Páginas siguientes a la primera, solo de la máquina seleccionada.
  final _extra = <ParoItem>[];
  int? _totalAmpliado;
  bool _cargandoMas = false;
  String? _errorMas;

  /// Cambiar de máquina invalida el offset: lo ampliado era de otra lista.
  void _cambiarMaquina(int? id, String? nombre) {
    setState(() {
      _maquinaId = id;
      _maquinaNombre = nombre;
      _extra.clear();
      _totalAmpliado = null;
      _errorMas = null;
    });
  }

  Future<void> _cargarMas(List<ParoItem> base) async {
    if (_cargandoMas) return;
    setState(() {
      _cargandoMas = true;
      _errorMas = null;
    });
    try {
      final siguiente = await ref.read(parosSiguientesProvider)(maquinaId: _maquinaId, offset: base.length + _extra.length);
      final ids = {for (final p in [...base, ..._extra]) p.id};
      if (!mounted) return;
      setState(() {
        _extra.addAll(siguiente.items.where((p) => !ids.contains(p.id)));
        _totalAmpliado = siguiente.total;
      });
    } catch (e) {
      if (mounted) setState(() => _errorMas = mensajeHumano(e));
    } finally {
      if (mounted) setState(() => _cargandoMas = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
    _maquinaNombre ??= maquinasAsync.value?.where((m) => m.id == _maquinaId).firstOrNull?.nombre;
    final nombresDeMaquina = {
      for (final m in maquinasAsync.value ?? const <MaquinaPanel>[]) m.id: m.nombre,
    };
    final paginaAsync = ref.watch(parosDeMaquinaProvider(_maquinaId));

    // Un refresco del servidor invalida lo ampliado a mano: los offsets cambian.
    ref.listen(parosDeMaquinaProvider(_maquinaId), (_, _) {
      if (_extra.isNotEmpty) setState(() => _extra.clear());
    });

    final base = paginaAsync.value?.items ?? const <ParoItem>[];
    final items = [...base, ..._extra];
    final total = _totalAmpliado ?? paginaAsync.value?.total ?? items.length;
    final estado = switch (estadoDePaginaDeParos(paginaAsync)) {
      ConDatos(:final datos) => EstadoDePantalla.desdeLista([...datos, ..._extra]),
      Vacio() => EstadoDePantalla.desdeLista(_extra),
      final otro => otro,
    };

    return Column(children: [
      Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: SelectorDeMaquina(
          maquinas: nombres,
          seleccion: _maquinaNombre,
          alElegir: (nombre) {
            final elegida = maquinasAsync.value?.where((m) => m.nombre == nombre).firstOrNull;
            _cambiarMaquina(elegida?.id, nombre);
          },
        ),
      ),
      Expanded(
        child: ListaPerezosa<ParoItem>(
          estado: estado,
          mensajeVacio: _maquinaId == null ? t.sinParosRegistrados : t.sinParos,
          iconoVacio: Icons.history_outlined,
          alReintentar: () => ref.invalidate(parosDeMaquinaProvider(_maquinaId)),
          padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral),
          itemBuilder: (context, p) => TarjetaDeParo(paro: p, nombreDeMaquina: nombresDeMaquina[p.maquinaId] ?? ''),
        ),
      ),
      if (items.isNotEmpty)
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral),
          child: PieDeListaPaginada(
            mostrados: items.length,
            total: total,
            cargando: _cargandoMas,
            error: _errorMas,
            alCargarMas: () => _cargarMas(base),
            alReintentar: () => _cargarMas(base),
          ),
        ),
    ]);
  }
}
