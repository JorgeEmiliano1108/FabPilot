// ADR 0069: Historial y nota técnica salen del menú y se abren desde cada máquina, con ella ya elegida.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';

class _Repo extends RepositorioVacio {
  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno', marca: '', modelo: '', umbral: 0.7, nivelDeRiesgo: 'sin_dato', modo: 'basico'),
      ];
}

void main() {
  for (final (seccion, boton, ruta) in [
    ('historial', 'Ver paros de esta máquina', '/historial'),
    ('informe', 'Escribir nota técnica', '/informe'),
  ]) {
    testWidgets('desde la máquina, «$boton» abre $ruta con ella elegida', (t) async {
      await montar(t, Rol.r04, repositorio: _Repo(), ruta: '/maquinas/7/$seccion');
      await t.tap(find.text(boton));
      await t.pumpAndSettle();
      expect(GoRouterAyuda.de(t).state.uri.toString(), '$ruta?maquina=7');
      expect(find.text('Torno'), findsOneWidget);
      expect(find.text('Elige una máquina'), findsNothing);
      expect(find.byType(BackButton), findsOneWidget);
    });
  }
}
