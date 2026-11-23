// ADR 0022: reglas de arquitectura de la app, comprobadas leyendo `lib/`. Equivalente en Dart del import-linter de los servicios.
// Cada regla se prueba dos veces: contra el código real (sin violaciones) y contra archivos inventados (debe detectarlas).
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;

const paquete = 'package:mantenimiento_predictivo/';
const niveles = ['atomos', 'moleculas', 'organismos', 'plantillas'];

/// Archivos de `lib/` sin los generados: ruta relativa a `lib/` -> contenido.
Map<String, String> leerLib() {
  final archivos = <String, String>{};
  for (final f in Directory('lib').listSync(recursive: true).whereType<File>()) {
    final ruta = p.posix.joinAll(p.split(p.relative(f.path, from: 'lib')));
    if (!ruta.endsWith('.dart') || ruta.endsWith('.g.dart') || ruta.startsWith('l10n/')) continue;
    archivos[ruta] = f.readAsStringSync();
  }
  return archivos;
}

/// Destinos de los `import` de un archivo, como ruta relativa a `lib/` o como `package:x/` externo.
List<String> imports(String ruta, String contenido) {
  final salida = <String>[];
  for (final m in RegExp(r'''^import\s+['"]([^'"]+)['"]''', multiLine: true).allMatches(contenido)) {
    final destino = m.group(1)!;
    if (destino.startsWith(paquete)) {
      salida.add(destino.substring(paquete.length));
    } else if (destino.startsWith('package:') || destino.startsWith('dart:')) {
      salida.add(destino);
    } else {
      salida.add(p.posix.normalize(p.posix.join(p.posix.dirname(ruta), destino)));
    }
  }
  return salida;
}

int? nivelDe(String ruta) {
  final partes = ruta.split('/');
  return partes.length > 1 && partes[0] == 'ui' ? niveles.indexOf(partes[1]) : null;
}

/// Regla 1 y 2: un nivel de `ui/` solo importa niveles inferiores o el mismo, y nunca estado, red, sesión, datos ni funciones.
List<String> violacionesDeUi(Map<String, String> archivos) {
  const prohibidos = ['nucleo/red/', 'nucleo/sesion/', 'datos/', 'funciones/', 'package:flutter_riverpod/', 'package:http/', 'package:drift/'];
  final v = <String>[];
  archivos.forEach((ruta, contenido) {
    final propio = nivelDe(ruta);
    if (propio == null) return;
    for (final d in imports(ruta, contenido)) {
      if (prohibidos.any(d.startsWith)) v.add('$ruta importa $d');
      final otro = nivelDe(d);
      if (otro != null && otro > propio) v.add('$ruta (${niveles[propio]}) importa un nivel superior: $d');
    }
  });
  return v;
}

/// Regla 5: ningún color ni tamaño de letra literal fuera de `nucleo/tema/`.
List<String> violacionesDeTokens(Map<String, String> archivos) {
  final literal = RegExp(r'Color\(0x|Colors\.|fontSize\s*:');
  return [
    for (final e in archivos.entries)
      if (!e.key.startsWith('nucleo/tema/') && literal.hasMatch(e.value)) '${e.key}: ${literal.firstMatch(e.value)!.group(0)}'
  ];
}

/// Regla 6: el dominio de cada función no depende de Flutter, de la red ni de la base local.
List<String> violacionesDeDominio(Map<String, String> archivos) {
  const prohibidos = ['package:flutter/', 'package:flutter_riverpod/', 'package:http/', 'package:drift/'];
  return [
    for (final e in archivos.entries)
      if (RegExp(r'^funciones/[^/]+/dominio/').hasMatch(e.key))
        for (final d in imports(e.key, e.value))
          if (prohibidos.any(d.startsWith) || d.startsWith('datos/') || d.contains('/datos/') || d.contains('/presentacion/')) '${e.key} importa $d'
  ];
}

/// Regla 7: sin `print` ni `debugPrint` (no deben salir tokens ni datos personales a los registros).
List<String> violacionesDeRegistro(Map<String, String> archivos) => [
      for (final e in archivos.entries)
        if (RegExp(r'\b(print|debugPrint)\(').hasMatch(e.value)) e.key
    ];

/// Las páginas viven en `funciones/<función>/presentacion/pantalla_*.dart`.
List<String> violacionesDePaginas(Map<String, String> archivos) => [
      for (final ruta in archivos.keys)
        if (p.posix.basename(ruta).startsWith('pantalla_') && !RegExp(r'^funciones/[^/]+/presentacion/pantalla_[a-z_]+\.dart$').hasMatch(ruta)) ruta
    ];

/// Regla 8: `funciones/` compone `ui/`; Material solo se importa en `ui/`, `nucleo/` y `datos/`.
/// Una página que construye sus propios widgets visuales rompe el sistema atómico (ADR 0022).
List<String> violacionesDeMaterial(Map<String, String> archivos) => [
      for (final e in archivos.entries)
        if (e.key.startsWith('funciones/') && imports(e.key, e.value).contains('package:flutter/material.dart')) e.key
    ];


/// Regla 9 (DT-43): todo organismo público debe tener su garantía de accesibilidad codificada en
/// `test/ui/organismos/organismos_test.dart`. Así ninguna pantalla tiene que repetir las tres pautas (DESIGN §10).
List<String> organismosSinAccesibilidad(Map<String, String> lib, String pruebas) {
  final publicos = <String>{};
  for (final e in lib.entries) {
    if (!e.key.startsWith('ui/organismos/') || e.key.endsWith('organismos.dart')) continue;
    for (final m in RegExp(r'^class\s+([A-Z][A-Za-z0-9_]*)', multiLine: true).allMatches(e.value)) {
      publicos.add(m.group(1)!);
    }
  }
  return publicos.where((c) => !pruebas.contains('$c(')).toList()..sort();
}

void main() {
  final lib = leerLib();

  group('El código real cumple el ADR 0022', () {
    test('se leyó lib/', () => expect(lib.length, greaterThan(10)));
    test('ui/: niveles y dependencias', () => expect(violacionesDeUi(lib), isEmpty));
    test('sin colores ni tamaños de letra literales fuera del tema', () => expect(violacionesDeTokens(lib), isEmpty));
    test('el dominio de cada función es puro', () => expect(violacionesDeDominio(lib), isEmpty));
    test('sin print ni debugPrint', () => expect(violacionesDeRegistro(lib), isEmpty));
    test('las páginas están en funciones/<f>/presentacion/', () => expect(violacionesDePaginas(lib), isEmpty));
    test('las funciones no importan Material: componen ui/', () => expect(violacionesDeMaterial(lib), isEmpty));
    test('todo organismo público tiene prueba de accesibilidad (DT-43)', () => expect(
          organismosSinAccesibilidad(lib, File('test/ui/organismos/organismos_test.dart').readAsStringSync()), isEmpty));
  });

  group('Las reglas detectan violaciones (control negativo)', () {
    test('un átomo que importa un organismo o Riverpod', () {
      final v = violacionesDeUi({
        'ui/atomos/boton.dart': "import '../organismos/tarjeta.dart';\nimport 'package:flutter_riverpod/flutter_riverpod.dart';",
        'ui/moleculas/campo.dart': "import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';",
        'ui/organismos/tarjeta.dart': "import '../atomos/boton.dart';\nimport 'package:flutter/material.dart';",
      });
      expect(v, hasLength(3));
    });
    test('un color o un tamaño de letra literal', () {
      expect(violacionesDeTokens({'ui/atomos/a.dart': 'Color(0xFF000000)', 'x.dart': 'Colors.red', 'y.dart': 'fontSize: 12', 'nucleo/tema/t.dart': 'Color(0xFF000000)'}), hasLength(3));
    });
    test('un dominio que importa Flutter, http o datos', () {
      expect(violacionesDeDominio({
        'funciones/paros/dominio/a.dart': "import 'package:flutter/material.dart';",
        'funciones/paros/dominio/b.dart': "import 'package:http/http.dart';",
        'funciones/paros/dominio/c.dart': "import '../datos/enviador_api.dart';",
        'funciones/paros/dominio/d.dart': "import 'puertos.dart';",
      }), hasLength(3));
    });
    test('un print o un debugPrint', () => expect(violacionesDeRegistro({'a.dart': "print('x');", 'b.dart': 'debugPrint(t);', 'c.dart': 'imprimir(x);'}), hasLength(2)));
    test('una página fuera de presentacion/', () {
      expect(violacionesDePaginas({'funciones/alerta/pantalla_alerta.dart': '', 'funciones/paros/presentacion/pantalla_paros.dart': ''}), ['funciones/alerta/pantalla_alerta.dart']);
    });
    test('un organismo sin prueba de accesibilidad', () => expect(
          organismosSinAccesibilidad({'ui/organismos/nuevo.dart': 'class NuevoOrganismo extends StatelessWidget {}'}, 'class CamposDeAcceso {}'),
          ['NuevoOrganismo']));
    test('una función que importa Material directamente', () {
      expect(
        violacionesDeMaterial({
          'funciones/alerta/presentacion/pantalla_alerta.dart': "import 'package:flutter/material.dart';",
          'funciones/paros/dominio/paro.dart': "import 'package:flutter/material.dart';",
          'funciones/paros/presentacion/pantalla_paros.dart': "import 'package:flutter/widgets.dart';",
          'ui/atomos/boton.dart': "import 'package:flutter/material.dart';",
        }),
        ['funciones/alerta/presentacion/pantalla_alerta.dart', 'funciones/paros/dominio/paro.dart'],
      );
    });
  });
}
