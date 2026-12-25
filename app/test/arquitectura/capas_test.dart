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

/// DT-106: las páginas no importan el repositorio de datos; pasan por providers. Las 13 de origen ya migraron: la lista quedó vacía y no debe volver a crecer.
const Set<String> paginasConRepositorio = {};

List<String> violacionesDeRepositorioEnPaginas(Map<String, String> archivos, {Set<String> congeladas = paginasConRepositorio}) => [
      for (final e in archivos.entries)
        if (e.key.contains('/presentacion/') &&
            !congeladas.contains(e.key) &&
            imports(e.key, e.value).contains('nucleo/datos/repositorio_api.dart'))
          '${e.key} importa el repositorio de datos'
    ];

/// Las páginas no abren la base local: registrar y cerrar sin conexión viven en `datos/`, que también refresca la cola.
List<String> violacionesDeBaseLocalEnPaginas(Map<String, String> archivos) => [
      for (final e in archivos.entries)
        if (e.key.contains('/presentacion/') && imports(e.key, e.value).any((d) => d.endsWith('datos/repositorio_local_provider.dart')))
          '${e.key} abre la base local'
    ];

/// La lista congelada no debe conservar páginas que ya migraron.
List<String> listaCongeladaObsoleta(Map<String, String> archivos, {Set<String> congeladas = paginasConRepositorio}) => [
      for (final r in congeladas)
        if (!imports(r, archivos[r] ?? '').contains('nucleo/datos/repositorio_api.dart')) r
    ];

void main() {
  final lib = leerLib();

  group('El código real cumple el ADR 0022', () {
    test('se leyó lib/', () => expect(lib.length, greaterThan(10)));
    test('ui/: niveles y dependencias', () => expect(violacionesDeUi(lib), isEmpty));
    test('sin colores ni tamaños de letra literales fuera del tema', () => expect(violacionesDeTokens(lib), isEmpty));
    test('el dominio de cada función es puro', () => expect(violacionesDeDominio(lib), isEmpty));
    test('sin print ni debugPrint', () => expect(violacionesDeRegistro(lib), isEmpty));
    test('las páginas están en funciones/<f>/presentacion/', () => expect(violacionesDePaginas(lib), isEmpty));
    test('ninguna página nueva importa el repositorio de datos (DT-106)', () => expect(violacionesDeRepositorioEnPaginas(lib), isEmpty));
    test('ninguna página abre la base local', () => expect(violacionesDeBaseLocalEnPaginas(lib), isEmpty));
    test('la lista congelada de DT-106 no tiene entradas obsoletas', () => expect(listaCongeladaObsoleta(lib), isEmpty));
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
    test('una página nueva que importa el repositorio de datos', () {
      const imp = "import '../../../nucleo/datos/repositorio_api.dart';";
      expect(violacionesDeRepositorioEnPaginas({'funciones/nueva/presentacion/pantalla_nueva.dart': imp}), hasLength(1));
      expect(violacionesDeRepositorioEnPaginas({'funciones/componentes/presentacion/pantalla_componentes.dart': imp},
          congeladas: {'funciones/componentes/presentacion/pantalla_componentes.dart'}), isEmpty);
    });
    test('una página que abre la base local', () {
      expect(violacionesDeBaseLocalEnPaginas({'funciones/paros/presentacion/pantalla_x.dart': "import '../datos/repositorio_local_provider.dart';"}), hasLength(1));
    });
    test('una entrada de la lista congelada que ya no importa el repositorio', () {
      const congeladas = {'funciones/a/presentacion/pantalla_a.dart', 'funciones/b/presentacion/pantalla_b.dart'};
      expect(listaCongeladaObsoleta({for (final r in congeladas) r: ''}, congeladas: congeladas), hasLength(2));
    });
    test('una página fuera de presentacion/', () {
      expect(violacionesDePaginas({'funciones/alerta/pantalla_alerta.dart': '', 'funciones/paros/presentacion/pantalla_paros.dart': ''}), ['funciones/alerta/pantalla_alerta.dart']);
    });
  });
}
