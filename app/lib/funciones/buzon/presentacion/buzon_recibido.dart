import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/moleculas/pie_de_lista_paginada.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/buzon_providers.dart';

/// RF-35: lo que se ha escrito en el Buzón, para el administrador de la aplicación (pestaña del panel).
class BuzonRecibido extends ConsumerStatefulWidget {
  const BuzonRecibido({super.key});

  @override
  ConsumerState<BuzonRecibido> createState() => _EstadoBuzonRecibido();
}

class _EstadoBuzonRecibido extends ConsumerState<BuzonRecibido> {
  bool _cargando = false;
  String? _error;

  Future<void> _cargarMas() async {
    final t = Textos.of(context);
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      await ref.read(buzonProvider.notifier).cargarMas();
    } catch (_) {
      if (mounted) setState(() => _error = t.errorCargar);
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  String _cuando(BuildContext context, DateTime fecha) {
    final local = fecha.toLocal();
    final material = MaterialLocalizations.of(context);
    return '${material.formatShortDate(local)} ${material.formatTimeOfDay(TimeOfDay.fromDateTime(local), alwaysUse24HourFormat: true)}';
  }

  String _nombreDeRol(Textos t, String codigo) => switch (Rol.desdeCodigo(codigo)) {
        Rol.r01 => t.rolR01,
        Rol.r04 => t.rolR04,
        _ => codigo,
      };

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final pagina = ref.watch(buzonProvider);
    final total = pagina.value?.total ?? 0;
    final estado = estadoDesdeAsync(pagina.whenData((p) => p.items));
    return Column(children: [
      Expanded(
        child: ListaPerezosa<RecomendacionItem>(
          estado: estado,
          mensajeVacio: t.buzonVacio,
          iconoVacio: Icons.inbox_outlined,
          alReintentar: () => ref.invalidate(buzonProvider),
          padding: const EdgeInsets.all(Tokens.margenLateral),
          itemBuilder: (context, r) => Card(
            margin: EdgeInsets.zero,
            child: ListTile(
              title: Text(r.texto),
              subtitle: Text('${r.pyme} · ${_nombreDeRol(t, r.rol)} · ${_cuando(context, r.creado)}'),
            ),
          ),
        ),
      ),
      if (estado case ConDatos(:final datos) when datos.length < total)
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: Tokens.margenLateral),
          child: PieDeListaPaginada(mostrados: datos.length, total: total, cargando: _cargando, error: _error, alCargarMas: _cargarMas),
        ),
    ]);
  }
}
