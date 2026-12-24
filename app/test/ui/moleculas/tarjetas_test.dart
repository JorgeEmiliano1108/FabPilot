// Tarjetas de lista: los datos de planta (causas E2E largas, nombres de máquina)
// deben caber sin desbordar y sin perder información.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../banco.dart';

const _causa = 'E2E-Robusto-2105-PRUEBA-DE-REGISTRO-DE-PARO-SIN-CONEXION-EN-PLANTA-CON-GUANTES';
final _inicio = DateTime.utc(2026, 11, 25, 9);

ParoItem _paro({String causa = _causa, DateTime? fin}) =>
    ParoItem(id: 1, maquinaId: 7, inicio: _inicio, fin: fin, tipo: 'no_planificado', causa: causa);

void main() {
  testWidgets('una causa larga se trunca a dos líneas y el texto completo queda en el tooltip', (t) async {
    await montarComponente(t, TarjetaDeParo(paro: _paro()), tam: const Size(360, 640));

    final texto = t.widget<Text>(find.text(_causa));
    expect(texto.maxLines, 2);
    expect(texto.overflow, TextOverflow.ellipsis);
    expect(find.byTooltip(_causa), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('la tarjeta de paro muestra a qué máquina pertenece', (t) async {
    await montarComponente(t,
        TarjetaDeParo(paro: _paro(causa: 'Ruido en husillo'), nombreDeMaquina: 'Torno CNC 03'),
        tam: const Size(360, 640));

    expect(find.text('Torno CNC 03'), findsOneWidget);
  });

  _calidad();
}

void _calidad() {
  testWidgets('la tarjeta de máquina muestra el porcentaje y el motivo más frecuente', (t) async {
    await montarComponente(t, TarjetaDeMaquina(maquina: MaquinaPanel(
      id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7,
      nivelDeRiesgo: 'alto', puntaje: 0.82,
      calidad: const CalidadDeMaquina(aceptadas: 96, rechazadas: 4,
          motivos: [MotivoDeRechazo(motivo: 'marca futura', conteo: 4)]),
    )), tam: const Size(412, 400));
    expect(find.text('4 % rechazado · marca futura'), findsOneWidget);
  });

  testWidgets('sin rechazos la casilla no añade ruido (lo dice el Hub)', (t) async {
    await montarComponente(t, TarjetaDeMaquina(maquina: MaquinaPanel(
      id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7,
      nivelDeRiesgo: 'alto', puntaje: 0.82,
      calidad: const CalidadDeMaquina(aceptadas: 96, rechazadas: 0),
    )), tam: const Size(412, 400));
    expect(find.textContaining('rechaz'), findsNothing);
  });
}
