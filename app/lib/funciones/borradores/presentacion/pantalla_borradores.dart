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

/// P5 · Lista de borradores (DESIGN.md §8): filtros por estado y acceso al detalle.
class PantallaBorradores extends ConsumerStatefulWidget {
  const PantallaBorradores({super.key});
  @override
  ConsumerState<PantallaBorradores> createState() => _EstadoBorradores();
}

class _EstadoBorradores extends ConsumerState<PantallaBorradores> {
  String? _filtro;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final filtros = [t.filtroPendientes, t.filtroAprobados, t.filtroRechazados];
    final seleccion = _filtro ?? t.filtroPendientes;
    final async = ref.watch(borradoresDemoProvider);
    final base = estadoDeAsync(async, mensajeDeError: t.estadoErrorCuerpo);
    final estado = base is ConDatos<List<BorradorDemo>> && base.datos.isEmpty ? const Vacio<List<BorradorDemo>>() : base;
    return PlantillaDeLista<List<BorradorDemo>>(
      estado: estado,
      mensajeVacio: t.borradoresVacio,
      iconoVacio: iconoVacioBorradores,
      alReintentar: () => ref.invalidate(borradoresDemoProvider),
      constructor: (borradores) {
        final visibles = borradores.where((b) => _estadoDe(b) == seleccion).toList()
          ..sort((a, b) => b.creadoEn.compareTo(a.creadoEn));
        return Column(children: [
          BarraDeFiltros(
            busqueda: '',
            alBuscar: (_) {},
            filtros: filtros,
            seleccion: seleccion,
            alFiltrar: (v) => setState(() => _filtro = v),
            mostrarBusqueda: false,
          ),
          if (visibles.isEmpty)
            Padding(padding: const EdgeInsets.all(24), child: Text(t.borradoresVacio))
          else
            for (final b in visibles) TarjetaDeBorrador(borrador: b, alAbrir: () => context.push('/borradores/${b.id}')),
        ]);
      },
    );
  }

  String _estadoDe(BorradorDemo b) => switch (b.estado) {
        'aprobado' => Textos.of(context).filtroAprobados,
        'rechazado' => Textos.of(context).filtroRechazados,
        _ => Textos.of(context).filtroPendientes,
      };
}
