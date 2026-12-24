// ADR 0066, etapa 9: lo que se viene a consultar va primero y nada habla en clave.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/ui/plantillas/plantillas.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';

class _Repo extends RepositorioVacio {
  @override
  Future<List<Notificacion>> notificaciones() async => [
        Notificacion(id: 1, tipo: 'mantenimiento', titulo: 'Toca cambio de aceite', cuerpo: 'Torno', leida: false, creado: DateTime.utc(2026, 12, 23, 15)),
      ];

  @override
  Future<List<ComponenteItem>> componentes() async => const [
        ComponenteItem(id: 1, nombre: 'Rodamiento 6205', tipo: 'rodamiento', activo: true, aprobado: true, fuente: 'Manual VF-2'),
      ];
}

void main() {
  testWidgets('una notificación dice su tipo en palabras y la fecha como el resto de la app', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/notificaciones');
    expect(find.text('Mantenimiento'), findsOneWidget);
    expect(find.text('mantenimiento'), findsNothing);
    expect(find.textContaining('2026-12-23'), findsNothing);
    expect(find.textContaining('23 dic 2026'), findsOneWidget);
  });

  testWidgets('Componentes: el catálogo va antes que pedir un manual', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/componentes');
    final lista = t.getTopLeft(find.text('Rodamiento 6205')).dy;
    expect(lista, lessThan(t.getTopLeft(find.text('Buscar manual en la web')).dy));
  });

  testWidgets('Bitácora dice por qué el botón está apagado', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/bitacora');
    expect(find.text('¿Qué hiciste?'), findsOneWidget);
    expect(find.text('Elige una máquina para escribir.'), findsOneWidget);
  });

  testWidgets('Historial vacío sin máquina elegida no habla de «esta máquina»', (t) async {
    await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/historial');
    expect(find.text('No hay paros registrados.'), findsOneWidget);
    expect(find.textContaining('esta máquina'), findsNothing);
  });

  for (final ruta in ['/paros', '/paros/nuevo', '/bitacora', '/componentes', '/historial', '/informe', '/tablero', '/buzon', '/notificaciones', '/plan-mantenimiento/1']) {
    testWidgets('en tableta, $ruta no estira sus campos a todo lo ancho', (t) async {
      await montar(t, Rol.r04, repositorio: _Repo(), tam: const Size(1280, 800), ruta: ruta);
      expect(t.getSize(find.byKey(AnchoDeLectura.clave)).width, 720);
    });
  }
}
