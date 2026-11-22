// Contrato S8a: la app no inventa rutas ni campos. Comprueba las rutas de `RutasDeAuth` y los campos que lee el cliente
// contra el OpenAPI publicado de C-03. Si el servidor renombra una ruta o un campo, esto falla antes que el usuario.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/red/rutas_de_auth.dart';
import 'package:yaml/yaml.dart';

Map<String, dynamic> _mapa(dynamic v) => (v as Map).cast<String, dynamic>();

/// Copia profunda a mapas/listas mutables: `YamlMap` es inmutable y el control negativo necesita romper el contrato.
dynamic _copia(dynamic v) => v is Map
    ? {for (final e in v.entries) '${e.key}': _copia(e.value)}
    : v is List
        ? [for (final x in v) _copia(x)]
        : v;

Map<String, dynamic> _resolver(Map<String, dynamic> spec, Map<String, dynamic> nodo) {
  final ref = nodo[r'$ref'];
  if (ref is! String) return nodo;
  final nombre = ref.split('/').last;
  return _mapa(_mapa(_mapa(spec['components'])['schemas'])[nombre]);
}

Set<String> _propiedades(Map<String, dynamic> spec, dynamic nodo) {
  var n = _resolver(spec, _mapa(nodo));
  final props = _mapa(n['properties']);
  if (props.containsKey('results')) {
    // DT-64: las listas llegan paginadas ({count, results}); los campos están en results.items.
    n = _resolver(spec, _mapa(_mapa(props['results'])['items']));
    return _mapa(n['properties']).keys.toSet();
  }
  if (n['type'] == 'array') n = _resolver(spec, _mapa(n['items']));
  final campos = n['properties'];
  return campos == null ? {} : _mapa(campos).keys.toSet();
}

dynamic _esquemaDe(Map<String, dynamic> operacion, String donde) {
  final contenedor = donde == 'petición' ? operacion['requestBody'] : _mapa(operacion['responses'])['200'];
  final contenido = _mapa(_mapa(contenedor)['content'])['application/json'];
  return _mapa(contenido)['schema'];
}

/// Devuelve los fallos del contrato. Vacío = la app y el servidor hablan lo mismo.
List<String> verificarContrato(Map<String, dynamic> spec) {
  final fallos = <String>[];
  final rutas = _mapa(spec['paths']);

  Map<String, dynamic>? operacion(String ruta, String metodo) {
    final r = rutas[ruta];
    if (r == null) {
      fallos.add('falta la ruta $ruta');
      return null;
    }
    final op = _mapa(r)[metodo];
    if (op == null) {
      fallos.add('falta $metodo $ruta');
      return null;
    }
    return _mapa(op);
  }

  void exige(bool condicion, String mensaje) {
    if (!condicion) fallos.add(mensaje);
  }

  void exigeCampos(Map<String, dynamic> op, String donde, Set<String> esperados) {
    final tienen = _propiedades(spec, _esquemaDe(op, donde));
    exige(esperados.every(tienen.contains), '$donde: faltan ${esperados.difference(tienen)}');
  }

  final acceso = operacion(RutasDeAuth.token, 'post');
  if (acceso != null) {
    exigeCampos(acceso, 'petición', {'email', 'password'});
    exigeCampos(acceso, 'respuesta', {'access', 'refresh'});
  }

  final refresco = operacion(RutasDeAuth.refresco, 'post');
  if (refresco != null) {
    exigeCampos(refresco, 'petición', {'refresh'});
    exigeCampos(refresco, 'respuesta', {'access', 'refresh'});
  }

  final cierre = operacion(RutasDeAuth.cierre, 'post');
  if (cierre != null) exigeCampos(cierre, 'petición', {'refresh'});

  final perfil = operacion(RutasDeAuth.perfil, 'get');
  if (perfil != null) {
    exigeCampos(perfil, 'respuesta', {'nombre', 'rol', 'pyme'});
    exige(!_propiedades(spec, _esquemaDe(perfil, 'respuesta')).contains('correo'), 'respuesta: el perfil no debe exponer el correo (API3:2023)');
  }

  return fallos;
}

/// Rutas y campos de la demo (P2 a P6): la app los lee del mismo contrato que el servidor publica.
List<String> verificarContratoDemo(Map<String, dynamic> spec) {
  final fallos = <String>[];
  final rutas = _mapa(spec['paths']);

  Map<String, dynamic>? operacion(String ruta, String metodo) {
    final r = rutas[ruta];
    if (r == null) {
      fallos.add('falta la ruta $ruta');
      return null;
    }
    final op = _mapa(r)[metodo];
    if (op == null) {
      fallos.add('falta $metodo $ruta');
      return null;
    }
    return _mapa(op);
  }

  void exigeCampos(Map<String, dynamic> op, String donde, Set<String> esperados) {
    final tienen = _propiedades(spec, _esquemaDe(op, donde));
    if (!esperados.every(tienen.contains)) fallos.add('$donde: faltan ${esperados.difference(tienen)}');
  }

  final maquinas = operacion('/api/v1/maquinas/', 'get');
  if (maquinas != null) exigeCampos(maquinas, 'respuesta', {'id', 'nombre', 'umbral', 'puntaje_riesgo', 'alerta_activa'});

  final paros = operacion('/api/v1/paros/', 'get');
  if (paros != null) {
    exigeCampos(paros, 'respuesta', {'id', 'maquina', 'maquina_nombre', 'inicio', 'fin', 'tipo', 'causa', 'duracion_horas', 'abierto'});
  }

  final alerta = operacion('/api/v1/alertas/{id}/', 'get');
  if (alerta != null) {
    exigeCampos(alerta, 'respuesta', {'id', 'codigo', 'maquina', 'maquina_nombre', 'puntaje', 'umbral', 'fecha', 'estado',
      'diagnostico', 'evidencias', 'repuesto', 'cantidad_sugerida', 'borrador_id', 'dentro_del_limite'});
  }

  final borradores = operacion('/api/v1/borradores/', 'get');
  if (borradores != null) {
    exigeCampos(borradores, 'respuesta', {'id', 'maquina', 'maquina_nombre', 'alerta', 'descripcion', 'repuesto',
      'repuesto_nombre', 'cantidad', 'monto', 'estado', 'editado', 'creado_en'});
  }

  operacion('/api/v1/tablero/', 'get');
  return fallos;
}

void main() {
  final archivo = File('../docs/contratos/nucleo.openapi.yaml');
  late Map<String, dynamic> spec;

  setUpAll(() {
    expect(archivo.existsSync(), isTrue, reason: 'falta ${archivo.path}; la prueba se ejecuta desde app/');
    spec = _mapa(_copia(loadYaml(archivo.readAsStringSync())));
  });

  test('las rutas de auth que usa la app existen con su método y sus campos', () {
    expect(verificarContrato(spec), isEmpty);
  });

  test('el control negativo detecta una ruta que desaparece', () {
    final roto = _mapa(_copia(spec));
    _mapa(roto['paths']).remove(RutasDeAuth.refresco);
    expect(verificarContrato(roto), contains('falta la ruta ${RutasDeAuth.refresco}'));
  });

  test('el control negativo detecta un campo que desaparece de la respuesta', () {
    final roto = _mapa(_copia(spec));
    final schemas = _mapa(_mapa(roto['components'])['schemas']);
    final refresco = _mapa(schemas['TokenRefresh']);
    _mapa(refresco['properties']).remove('refresh');
    expect(verificarContrato(roto).join('\n'), contains('respuesta: faltan {refresh}'));
  });

  test('las rutas y campos de la demo que usa la app están en el contrato', () {
    expect(verificarContratoDemo(spec), isEmpty);
  });

  test('el control negativo detecta un campo de la demo que desaparece', () {
    final roto = _mapa(_copia(spec));
    final schemas = _mapa(_mapa(roto['components'])['schemas']);
    _mapa(_mapa(schemas['MaquinaSerializador'])['properties']).remove('puntaje_riesgo');
    expect(verificarContratoDemo(roto).join('\n'), contains('puntaje_riesgo'));
  });

  test('el control negativo detecta un perfil que expone el correo', () {
    final roto = _mapa(_copia(spec));
    final schemas = _mapa(_mapa(roto['components'])['schemas']);
    final perfil = _mapa(schemas['PerfilSerializador']);
    _mapa(perfil['properties'])['correo'] = {'type': 'string'};
    expect(verificarContrato(roto).join('\n'), contains('no debe exponer el correo'));
  });
}
