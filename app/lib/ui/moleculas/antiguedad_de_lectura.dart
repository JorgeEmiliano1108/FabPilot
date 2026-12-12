import 'package:flutter/material.dart';

import '../../l10n/textos.dart';

/// Unidad de la antigüedad de una Lectura. La cantidad es un entero redondeado hacia abajo.
enum UnidadDeAntiguedad { minutos, horas, dias }

/// DT-86: edad legible de la última Lectura. Pura y con reloj inyectable para poder probarla.
({int cantidad, UnidadDeAntiguedad unidad}) antiguedadDe(DateTime marca, DateTime ahora) {
  final edad = ahora.difference(marca);
  if (edad.inMinutes < 60) return (cantidad: edad.inMinutes, unidad: UnidadDeAntiguedad.minutos);
  if (edad.inHours < 24) return (cantidad: edad.inHours, unidad: UnidadDeAntiguedad.horas);
  return (cantidad: edad.inDays, unidad: UnidadDeAntiguedad.dias);
}

/// «Última lectura: hace 5 min». Solo para Máquinas en Modo Predictivo: en Básico no hay lecturas.
class AntiguedadDeLectura extends StatelessWidget {
  const AntiguedadDeLectura({super.key, required this.marca, this.ahora});
  final DateTime marca;
  final DateTime? ahora;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final edad = antiguedadDe(marca, ahora ?? DateTime.now());
    final texto = switch (edad.unidad) {
      UnidadDeAntiguedad.minutos => t.haceMinutos(edad.cantidad),
      UnidadDeAntiguedad.horas => t.haceHoras(edad.cantidad),
      UnidadDeAntiguedad.dias => t.haceDias(edad.cantidad),
    };
    return Text('${t.ultimaLectura}: $texto');
  }
}
