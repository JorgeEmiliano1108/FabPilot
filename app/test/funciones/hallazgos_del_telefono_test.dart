// Defectos vistos al usar la app en un teléfono (ADR 0066, etapa 10).
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../ayudas.dart';

class _Repo extends RepositorioVacio {
  _Repo([this.cuantas = 2]);
  final int cuantas;

  @override
  Future<ColaDeHoy> hoy() async => ColaDeHoy(
        decision: GrupoDeHoy(items: [
          ItemDeHoy(tipo: 'mantenimiento', id: 1, maquinaId: 1, maquinaNombre: 'Torno CNC 03',
              titulo: 'Mantenimiento sugerido para Torno CNC 03', detalle: 'Fecha sugerida: 2026-12-23.', estado: 'pendiente',
              creado: '2026-12-23T09:00:00Z'),
        ]),
        operacion: const GrupoDeHoy(items: []),
        analisis: const GrupoDeHoy(items: []),
      );

  @override
  Future<List<MaquinaPanel>> panel() async => [
        for (var i = 1; i <= cuantas; i++)
          MaquinaPanel(id: i, nombre: 'Máquina $i', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'bajo', modo: 'basico'),
      ];
}

void main() {
  testWidgets('con letra grande el tipo de paro se apila en vez de recortarse', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/paros/nuevo', escala: 2);
    final uno = t.getCenter(find.text('No planificado'));
    final otro = t.getCenter(find.text('Planificado'));
    expect(otro.dy, greaterThan(uno.dy + 24));
  });

  for (final (cuantas, conTeclado) in [(2, false), (9, true)]) {
    testWidgets('con $cuantas máquinas el selector ${conTeclado ? 'abre' : 'no abre'} el teclado solo', (t) async {
      await montar(t, Rol.r04, repositorio: _Repo(cuantas), ruta: '/paros/nuevo');
      await t.tap(find.byType(SelectorDeMaquina));
      await t.pumpAndSettle();
      expect(t.testTextInput.isVisible, conTeclado);
    });
  }

  testWidgets('en Máquinas, las máquinas van antes que el aviso de Modo Básico', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/maquinas');
    expect(t.getTopLeft(find.byType(TarjetaDeMaquina).first).dy, lessThan(t.getTopLeft(find.byType(BannerDeEstado)).dy));
  });

  testWidgets('con la letra al máximo, la acción de «Lo primero» se ve sin desplazar', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), escala: 2);
    final revisar = t.getRect(find.widgetWithText(BotonPrincipal, 'Ver plan'));
    final registrar = t.getRect(find.widgetWithText(BotonPrincipal, 'Registrar paro de línea'));
    expect(revisar.bottom, lessThan(registrar.top));
  });
}
