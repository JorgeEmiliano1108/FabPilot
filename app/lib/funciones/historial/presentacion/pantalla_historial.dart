import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/presentacion/pantalla_maquinas.dart';
import '../../paros/datos/paros_notifier.dart';

/// RF-21: historial de una Máquina, paginado por C-03. El servidor decide el filtro (RF-02).
class PantallaHistorial extends ConsumerStatefulWidget {
  const PantallaHistorial({super.key});

  @override
  ConsumerState<PantallaHistorial> createState() => _EstadoHistorial();
}

class _EstadoHistorial extends ConsumerState<PantallaHistorial> {
  int? _maquinaId;
  String? _maquinaNombre;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final maquinasAsync = ref.watch(panelProvider);
    final nombres = maquinasAsync.value?.map((m) => m.nombre).toList() ?? const <String>[];
    final async = ref.watch(parosProvider);
    final estado = _filtrado(async, _maquinaId);

    return Column(children: [
      Padding(
        padding: const EdgeInsets.all(Tokens.margenLateral),
        child: SelectorDeMaquina(
          maquinas: nombres,
          seleccion: _maquinaNombre,
          alElegir: (nombre) {
            final elegida = maquinasAsync.value?.where((m) => m.nombre == nombre).firstOrNull;
            setState(() {
              _maquinaNombre = nombre;
              _maquinaId = elegida?.id;
            });
          },
        ),
      ),
      Expanded(
        child: PlantillaDeLista(
          estado: estado,
          mensajeVacio: t.sinParos,
          iconoVacio: Icons.history_outlined,
          alReintentar: () => ref.read(parosProvider.notifier).refrescar(),
          constructor: (paros) => Padding(
            padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral),
            child: Column(children: [
              for (final p in paros) Padding(padding: const EdgeInsets.only(bottom: Tokens.e3), child: TarjetaDeParo(paro: p)),
            ]),
          ),
        ),
      ),
    ]);
  }

  EstadoDePantalla<List<ParoItem>> _filtrado(AsyncValue<List<ParoItem>> async, int? maquinaId) {
    final estado = estadoDesdeAsync(async);
    return switch (estado) {
      ConDatos(:final datos) => ConDatos(datos.where((p) => maquinaId == null || p.maquinaId == maquinaId).toList()),
      Cargando() => const Cargando<List<ParoItem>>(),
      Vacio() => const Vacio<List<ParoItem>>(),
      ErrorDePantalla(:final mensaje) => ErrorDePantalla<List<ParoItem>>(mensaje),
      SinConexion() => const SinConexion<List<ParoItem>>(null),
    };
  }
}
