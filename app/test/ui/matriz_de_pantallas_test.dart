// Matriz de pantallas (auditoría UX del 2026-12-09): cada pantalla de cada rol, en cuatro anchos
// y dos escalas de texto, tiene que montarse sin desbordarse; y en el tamaño estándar cumple las
// tres pautas de accesibilidad. Es la verificación repetible de lo que en un emulador se hace a mano.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../ayudas.dart';

const _tamanos = <(String, Size)>[
  ('320', Size(320, 568)),
  ('412', Size(412, 915)),
  ('700', Size(700, 1000)),
  ('1280', Size(1280, 900)),
];

/// Rutas de nivel superior y de detalle que cada rol puede abrir hoy (destinos.dart).
const _rutas = <(Rol, String)>[
  (Rol.r04, '/hoy'),
  (Rol.r04, '/maquinas'),
  (Rol.r04, '/paros'),
  (Rol.r04, '/mantenimiento'),
  (Rol.r04, '/historial'),
  (Rol.r04, '/informe'),
  (Rol.r04, '/paros/nuevo'),
  (Rol.r04, '/componentes'),
  (Rol.r04, '/bitacora'),
  (Rol.r04, '/tablero'),
  (Rol.r04, '/notificaciones'),
  (Rol.r04, '/buzon'),
  (Rol.r04, '/maquinas/1'),
  (Rol.r04, '/alertas/1'),
  (Rol.r04, '/plan-mantenimiento/1'),
];

void main() {
  for (final (rol, ruta) in _rutas) {
    for (final (nombreTam, tam) in _tamanos) {
      for (final escala in [1.0, 2.0]) {
        testWidgets('${rol.codigo} $ruta · $nombreTam dp · texto x$escala', (t) async {
          await montar(t, rol, tam: tam, escala: escala);
          GoRouterAyuda.de(t).go(ruta);
          await t.pumpAndSettle();
        });
      }
    }
    testWidgets('${rol.codigo} $ruta · pautas de accesibilidad', (t) async {
      await montar(t, rol);
      GoRouterAyuda.de(t).go(ruta);
      await t.pumpAndSettle();
      final manejo = t.ensureSemantics();
      await expectLater(t, meetsGuideline(androidTapTargetGuideline));
      await expectLater(t, meetsGuideline(labeledTapTargetGuideline));
      await expectLater(t, meetsGuideline(textContrastGuideline));
      manejo.dispose();
    });
  }
}
