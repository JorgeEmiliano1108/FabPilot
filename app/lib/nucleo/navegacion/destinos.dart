import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../sesion/rol.dart';

/// Destinos principales y pantalla inicial por rol (DESIGN §3.2). Lo que el rol no puede hacer NO se muestra.
/// D-33 / ADR 0021: el servidor solo emite R-01 (Administrador = antes R-01 + R-02 + R-03), R-04 (Técnico) y R-05. Los valores r02 y r03 siguen
/// en el enum solo para no romper pruebas viejas de la app; se comportan igual que r01 y el servidor ya no los entrega.
enum Destino {
  maquinas('/maquinas', Icons.precision_manufacturing_outlined, Icons.precision_manufacturing),
  paros('/paros', Icons.build_circle_outlined, Icons.build_circle),
  borradores('/borradores', Icons.description_outlined, Icons.description),
  tablero('/tablero', Icons.bar_chart_outlined, Icons.bar_chart);

  const Destino(this.ruta, this.icono, this.iconoActivo);
  final String ruta;
  final IconData icono, iconoActivo;

  String etiqueta(Textos t) => switch (this) {
        Destino.maquinas => t.tituloMaquinas,
        Destino.paros => t.tituloParos,
        Destino.borradores => t.tituloBorradores,
        Destino.tablero => t.tituloTablero,
      };
}

const destinosPorRol = <Rol, List<Destino>>{
  Rol.r01: [Destino.maquinas, Destino.paros, Destino.borradores, Destino.tablero],
  Rol.r02: [Destino.maquinas, Destino.paros, Destino.borradores, Destino.tablero],
  Rol.r03: [Destino.maquinas, Destino.paros, Destino.borradores, Destino.tablero],
  Rol.r04: [Destino.paros], // un solo destino: sin barra inferior [Supuesto S-1]
  Rol.r05: [],
};

const pantallaInicialPorRol = <Rol, String>{
  Rol.r01: '/maquinas',
  Rol.r02: '/maquinas',
  Rol.r03: '/maquinas',
  Rol.r04: '/paros',
  Rol.r05: '/sin-acceso',
};

/// La campana (P7) la ve el Administrador (RF-12).
bool tieneCampana(Rol r) => r == Rol.r01 || r == Rol.r02 || r == Rol.r03;

/// Rutas permitidas por rol. Es solo ocultar: el servidor vuelve a decidir (RNF-03).
const rolesPorPrefijo = <String, Set<Rol>>{
  '/maquinas': {Rol.r01, Rol.r02, Rol.r03},
  '/paros': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/borradores': {Rol.r01, Rol.r02, Rol.r03},
  '/tablero': {Rol.r01, Rol.r02, Rol.r03},
  '/alerta': {Rol.r01, Rol.r02, Rol.r03},
  '/notificaciones': {Rol.r01, Rol.r02, Rol.r03},
};

bool rutaPermitida(Rol rol, String ruta) {
  if (ruta == '/sin-acceso') return true;
  for (final e in rolesPorPrefijo.entries) {
    if (ruta == e.key || ruta.startsWith('${e.key}/')) return e.value.contains(rol);
  }
  return false; // denegar por defecto
}
