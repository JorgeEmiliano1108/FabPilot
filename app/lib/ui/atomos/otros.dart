import 'package:flutter/material.dart';

import '../../nucleo/tema/tokens.dart';

class OpcionSegmentada<T> {
  const OpcionSegmentada(this.valor, this.etiqueta);
  final T valor;
  final String etiqueta;
}

/// Control segmentado (DESIGN.md §5): opciones de selección única, 48 dp de alto, una siempre seleccionada.
class ControlSegmentado<T> extends StatelessWidget {
  const ControlSegmentado({super.key, required this.opciones, required this.seleccion, required this.alCambiar});
  final List<OpcionSegmentada<T>> opciones;
  final T seleccion;
  final ValueChanged<T> alCambiar;

  @override
  Widget build(BuildContext context) => ConstrainedBox(
        constraints: const BoxConstraints(minHeight: Tokens.objetivoMinimo),
        child: SegmentedButton<T>(
          segments: [for (final o in opciones) ButtonSegment<T>(value: o.valor, label: Text(o.etiqueta))],
          selected: {seleccion},
          showSelectedIcon: false,
          onSelectionChanged: (s) => alCambiar(s.first),
          style: const ButtonStyle(minimumSize: WidgetStatePropertyAll(Size(Tokens.objetivoMinimo, Tokens.objetivoMinimo))),
        ),
      );
}

/// Insignia numérica sobre un icono (campana, barra inferior). 0 no se muestra; más de 99 es «99+». El lector oye `etiqueta`.
class Insignia extends StatelessWidget {
  const Insignia({super.key, required this.cantidad, required this.etiqueta, required this.child});
  final int cantidad;
  final String etiqueta;
  final Widget child;

  @override
  Widget build(BuildContext context) => Semantics(
        label: etiqueta,
        child: ExcludeSemantics(
          child: Badge(isLabelVisible: cantidad > 0, label: Text(cantidad > 99 ? '99+' : '$cantidad'), child: child),
        ),
      );
}

/// Bloque gris con la forma del contenido que llega (RNF-08). Sin animación ni anuncio: la plantilla anuncia «Cargando» una vez.
class BloqueEsqueleto extends StatelessWidget {
  const BloqueEsqueleto({super.key, this.ancho = double.infinity, this.alto = 16});
  final double ancho, alto;

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
        child: Container(
          width: ancho,
          height: alto,
          decoration: BoxDecoration(
            color: Theme.of(context).colorScheme.onSurface.withValues(alpha: 0.08),
            borderRadius: BorderRadius.circular(Tokens.rRadioCampo),
          ),
        ),
      );
}

/// Progreso (DESIGN.md §5): determinado con pasos («Enviando 2 de 3») o continuo con mensaje. Es región viva: el lector anuncia los cambios.
class IndicadorDeProgreso extends StatelessWidget {
  const IndicadorDeProgreso({super.key, required this.mensaje, this.actual, this.total});
  final String mensaje;
  final int? actual, total;

  @override
  Widget build(BuildContext context) {
    final valor = (actual != null && total != null && total! > 0) ? actual! / total! : null;
    return Semantics(
      container: true,
      liveRegion: true,
      label: mensaje,
      excludeSemantics: true,
      child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        LinearProgressIndicator(value: valor),
        const SizedBox(height: Tokens.e2),
        Text(mensaje),
      ]),
    );
  }
}

const _mesesCortos = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

/// Fecha corta en español para las tarjetas de la demo («20 nov, 14:05»). Evita depender de datos de `intl` sin inicializar.
String fechaCorta(DateTime f) {
  final h = f.hour.toString().padLeft(2, '0'), m = f.minute.toString().padLeft(2, '0');
  return '${f.day} ${_mesesCortos[f.month - 1]}, $h:$m';
}

/// Duración legible («3.5 h», «45 min»).
String duracionLegible(double? horas) {
  if (horas == null) return '—';
  if (horas < 1) return '${(horas * 60).round()} min';
  return '${horas.toStringAsFixed(horas == horas.roundToDouble() ? 0 : 1)} h';
}

// Iconos de estado vacío por pantalla: las páginas no importan Material (ADR 0022).
const iconoVacioMaquinas = Icons.precision_manufacturing_outlined;
const iconoVacioParos = Icons.build_circle_outlined;
const iconoVacioBorradores = Icons.description_outlined;
const iconoVacioTablero = Icons.bar_chart_outlined;
const iconoVacioAlerta = Icons.notification_important_outlined;
