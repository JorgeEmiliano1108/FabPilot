// Matriz de accesibilidad (DT-34): las tres pautas de Flutter (objetivo táctil de Android, objetivo con etiqueta y contraste de
// texto) en cada pantalla de cada rol, fuera del tamaño estándar de 412 dp: en 320, 700 y 1280 dp con tema claro, y en 412 dp con
// tema oscuro. Complementa a `matriz_de_pantallas_test.dart`, que ya cubre 412 dp en tema claro. Lo que falle aquí es un hallazgo
// real de accesibilidad: se registra en `docs/deuda-tecnica.md` (DT-34), no se silencia.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/modo_de_tema.dart';

import '../ayudas.dart';
import 'banco.dart';

const _casos = <(String, Size, ThemeMode)>[
  ('320 claro', Size(320, 568), ThemeMode.light),
  ('700 claro', Size(700, 1000), ThemeMode.light),
  ('1280 claro', Size(1280, 900), ThemeMode.light),
  ('412 oscuro', Size(412, 915), ThemeMode.dark),
];

/// Rutas de nivel superior y de detalle que cada rol puede abrir hoy (destinos.dart).
const _rutas = <(Rol, String)>[
  (Rol.r01, '/hoy'),
  (Rol.r01, '/maquinas'),
  (Rol.r01, '/paros'),
  (Rol.r01, '/borradores'),
  (Rol.r01, '/componentes'),
  (Rol.r01, '/bitacora'),
  (Rol.r01, '/historial'),
  (Rol.r01, '/informe'),
  (Rol.r01, '/tablero'),
  (Rol.r01, '/notificaciones'),
  (Rol.r01, '/buzon'),
  (Rol.r01, '/maquinas/1'),
  (Rol.r01, '/alertas/1'),
  (Rol.r01, '/plan-mantenimiento/1'),
  (Rol.r04, '/maquinas'),
  (Rol.r04, '/paros'),
  (Rol.r04, '/bitacora'),
  (Rol.r04, '/historial'),
  (Rol.r04, '/informe'),
  (Rol.r04, '/buzon'),
  (Rol.r04, '/maquinas/1'),
  (Rol.r04, '/alertas/1'),
  (Rol.r04, '/plan-mantenimiento/1'),
];

/// Falsos positivos de `textContrastGuideline` (DT-109): texto centrado en una fracción subpíxel que el antialiasing aclara. En esos casos
/// se conservan las pautas de objetivo táctil y de etiqueta, y el contraste se mide con los colores reales (`contrasteReal`).
const _contrasteMedidoPorColor = <String, String>{
  'R-01 /paros · 700 claro': 'Mostrando 0 de 0',
};

void main() {
  for (final (rol, ruta) in _rutas) {
    final nombreRol = rol == Rol.r01 ? 'R-01' : 'R-04';
    for (final (nombre, tam, modo) in _casos) {
      final titulo = '$nombreRol $ruta · $nombre';
      testWidgets('$titulo · pautas de accesibilidad', (t) async {
        final c = await montar(t, rol, tam: tam);
        c.read(modoDeTemaProvider.notifier).cambiar(modo);
        GoRouterAyuda.de(t).go(ruta);
        await t.pumpAndSettle();
        final manejo = t.ensureSemantics();
        await expectLater(t, meetsGuideline(androidTapTargetGuideline));
        await expectLater(t, meetsGuideline(labeledTapTargetGuideline));
        final texto = _contrasteMedidoPorColor[titulo];
        if (texto == null) {
          await expectLater(t, meetsGuideline(textContrastGuideline));
        } else {
          expect(contrasteReal(t, find.text(texto)), greaterThanOrEqualTo(4.5));
        }
        manejo.dispose();
      });
    }
  }
}
