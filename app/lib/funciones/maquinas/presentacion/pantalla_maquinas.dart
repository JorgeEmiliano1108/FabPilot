import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../datos/demo/estado.dart';
import '../../../nucleo/demo/modelos.dart';
import '../../../datos/demo/proveedores.dart';
import '../../../l10n/textos.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/organismos/organismos.dart';
import '../../../ui/plantillas/plantillas.dart';

/// P2 · Máquinas y nivel de riesgo (DESIGN.md §8). Ordena por riesgo descendente y abre P4 si hay alerta.
class PantallaMaquinas extends ConsumerStatefulWidget {
  const PantallaMaquinas({super.key});
  @override
  ConsumerState<PantallaMaquinas> createState() => _EstadoMaquinas();
}

class _EstadoMaquinas extends ConsumerState<PantallaMaquinas> {
  String _busqueda = '';
  String? _filtro;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final async = ref.watch(maquinasDemoProvider);
    final paros = ref.watch(parosDemoProvider).value ?? const <ParoDemo>[];
    final base = estadoDeAsync(async, mensajeDeError: t.estadoErrorCuerpo);
    final estado = base is ConDatos<List<MaquinaDemo>> && base.datos.isEmpty ? const Vacio<List<MaquinaDemo>>() : base;
    final filtros = [t.filtroTodos, t.filtroAlto, t.filtroMedio, t.filtroBajo];
    final seleccion = _filtro ?? t.filtroTodos;

    return PlantillaDeLista<List<MaquinaDemo>>(
      estado: estado,
      mensajeVacio: t.maquinasVacio,
      iconoVacio: iconoVacioMaquinas,
      alReintentar: () => ref.invalidate(maquinasDemoProvider),
      constructor: (maquinas) {
        final visibles = maquinas
            .where((m) => m.nombre.toLowerCase().contains(_busqueda.toLowerCase()))
            .where((m) => seleccion == t.filtroTodos || _etiqueta(t, nivelDeRiesgo(m.puntajeRiesgo, m.umbral)) == seleccion)
            .toList()
          ..sort((a, b) => b.puntajeRiesgo.compareTo(a.puntajeRiesgo));
        return Column(children: [
          BarraDeFiltros(
            busqueda: _busqueda,
            alBuscar: (v) => setState(() => _busqueda = v),
            filtros: filtros,
            seleccion: seleccion,
            alFiltrar: (v) => setState(() => _filtro = v),
            etiquetaBusqueda: t.buscarMaquina,
          ),
          for (final m in visibles)
            TarjetaDeMaquina(
              maquina: m,
              alAbrir: () => m.alertaActiva == null
                  ? mostrarDetalleDeMaquina(context, m, paros)
                  : context.push('/alerta/${m.alertaActiva}'),
            ),
        ]);
      },
    );
  }

  String _etiqueta(Textos t, NivelDeRiesgo nivel) =>
      switch (nivel) { NivelDeRiesgo.bajo => t.filtroBajo, NivelDeRiesgo.medio => t.filtroMedio, NivelDeRiesgo.alto => t.filtroAlto };
}
