// DT-86: el panel aprende la última Lectura y distingue una Máquina muda de una en Modo Básico.
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';

MaquinaPanel _maquina({String modo = 'predictivo', double? puntaje, DateTime? ultimaLectura}) => MaquinaPanel(
      id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7,
      nivelDeRiesgo: 'sin_dato', modo: modo, puntaje: puntaje, ultimaLectura: ultimaLectura,
    );

void main() {
  test('fromJson lee la última Lectura y tolera su ausencia', () {
    final con = MaquinaPanel.fromJson({
      'id': 7, 'nombre': 'Torno', 'umbral': '0.70', 'modo': 'predictivo',
      'ultima_lectura': '2026-12-11T09:58:00+00:00',
    });
    expect(con.ultimaLectura, DateTime.utc(2026, 12, 11, 9, 58));
    expect(MaquinaPanel.fromJson({'id': 7, 'nombre': 'Torno', 'umbral': '0.70'}).ultimaLectura, isNull);
  });

  test('una Máquina muda solo lo es en Modo Predictivo y sin evidencia', () {
    expect(_maquina().esMuda, isTrue); // predictivo, sin Lectura ni Puntaje
    expect(_maquina(puntaje: 0.2).esMuda, isFalse); // hubo evaluación: tuvo Lecturas
    expect(_maquina(ultimaLectura: DateTime.utc(2026, 12, 11)).esMuda, isFalse);
    expect(_maquina(modo: 'basico').esMuda, isFalse); // en Básico la ausencia es la propuesta
  });

  _calidadDelPanel();
}

void _calidadDelPanel() {
  test('fromJson lee la calidad; un cero real no se confunde con ausencia', () {
    final con = MaquinaPanel.fromJson({
      'id': 7, 'nombre': 'Torno', 'umbral': '0.70',
      'calidad': {'aceptadas': 96, 'rechazadas': 0, 'motivos': <dynamic>[]},
    });
    expect(con.calidad!.rechazadas, 0);
    expect(con.calidad!.porcentajeRechazo, 0);
    expect(MaquinaPanel.fromJson({'id': 7, 'nombre': 'Torno', 'umbral': '0.70'}).calidad, isNull);
  });
}
