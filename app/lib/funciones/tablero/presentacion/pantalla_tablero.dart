import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../datos/demo/estado.dart';
import '../../../nucleo/demo/modelos.dart';
import '../../../datos/demo/proveedores.dart';
import '../../../l10n/textos.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/organismos/organismos.dart';
import '../../../ui/plantillas/plantillas.dart';

String _mesDe(DateTime d) => '${d.year}-${d.month.toString().padLeft(2, '0')}';
String _valor(double? v, {int decimales = 1}) => v == null ? '—' : v.toStringAsFixed(decimales);

/// P6 · Tablero de indicadores (DESIGN.md §8). Solo lectura; sin datos no se muestran ceros.
class PantallaTablero extends ConsumerStatefulWidget {
  const PantallaTablero({super.key});
  @override
  ConsumerState<PantallaTablero> createState() => _EstadoTablero();
}

class _EstadoTablero extends ConsumerState<PantallaTablero> {
  int? _maquina;
  bool _mesActual = true;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final ahora = DateTime.now();
    final anterior = DateTime(ahora.year, ahora.month - 1, 1);
    final mes = _mesActual ? _mesDe(ahora) : _mesDe(anterior);
    final maquinas = ref.watch(maquinasDemoProvider).value ?? const <MaquinaDemo>[];
    final async = ref.watch(tableroDemoProvider((maquina: _maquina, mes: mes)));
    final base = estadoDeAsync(async, mensajeDeError: t.estadoErrorCuerpo);
    final estado = base is ConDatos<TableroDemo> && base.datos.sinDatos ? const Vacio<TableroDemo>() : base;

    return PlantillaDeLista<TableroDemo>(
      estado: estado,
      mensajeVacio: t.tableroVacio,
      iconoVacio: iconoVacioTablero,
      alReintentar: () => ref.invalidate(tableroDemoProvider),
      constructor: (tablero) {
        final horas = tablero.horas;
        final comparacion = tablero.horasAnterior == null ? null : t.comparacionAnterior('${_valor(tablero.horasAnterior)} ${t.horasUnidad}');
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          FiltrosDeTablero(
            maquinas: [for (final m in maquinas) (m.id, m.nombre)],
            maquina: _maquina,
            alCambiarMaquina: (v) => setState(() => _maquina = v),
            mes: _mesActual,
            alCambiarMes: (v) => setState(() => _mesActual = v),
            todas: t.todasLasMaquinas,
            etiquetaActual: t.mesActual,
            etiquetaAnterior: t.mesAnterior,
          ),
          TarjetaDeIndicador(
            titulo: t.horasParoNoPlanificado,
            valor: _valor(horas),
            unidad: t.horasUnidad,
            explicacion: t.horasParoNoPlanificado,
            comparacion: comparacion,
          ),
          const SizedBox(height: 12),
          LayoutBuilder(builder: (c, limites) {
            final ancho = (limites.maxWidth - 12) / 2;
            Widget tarjeta(String titulo, double? valor, String unidad, String explicacion) => SizedBox(
                  width: ancho,
                  child: TarjetaDeIndicador(titulo: titulo, valor: _valor(valor), unidad: unidad, explicacion: explicacion),
                );
            return Wrap(spacing: 12, runSpacing: 12, children: [
              tarjeta(t.precisionAlertas, tablero.precisionAlertas, t.porcentajeUnidad, t.precisionAlertas),
              tarjeta(t.mtbf, tablero.mtbf, t.horasUnidad, t.mtbf),
              tarjeta(t.mttr, tablero.mttr, t.horasUnidad, t.mttr),
              tarjeta(t.disponibilidad, tablero.disponibilidad, t.porcentajeUnidad, t.disponibilidad),
              tarjeta(t.diasAlertaRepuesto, tablero.diasAlertaRepuesto, t.diasUnidad, t.diasAlertaRepuesto),
              tarjeta(t.aprobadosSinEdicion, tablero.aprobadosSinEdicion, t.porcentajeUnidad, t.aprobadosSinEdicion),
            ]);
          }),
          const SizedBox(height: 24),
          GraficoDeTendencia(puntos: tablero.tendencia),
        ]);
      },
    );
  }
}
