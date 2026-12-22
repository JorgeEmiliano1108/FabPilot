import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../sesion/rol.dart';

/// Destinos principales y pantalla inicial por rol (DESIGN §3.2, ADR 0033). Lo que el rol no puede hacer NO se muestra.
/// D-33 / ADR 0021: el servidor solo emite R-01 (Administrador), R-04 (Técnico) y R-05. Los valores r02/r03 siguen en el enum
/// solo para no romper pruebas viejas; se comportan como r01. RF-10 se reabrió en la Ola 4: el tablero
/// de indicadores es un destino secundario de R-01 (los O-01…O-04 originales siguen fuera).
enum Destino {
  hoy('/hoy', Icons.today_outlined, Icons.today),
  maquinas('/maquinas', Icons.precision_manufacturing_outlined, Icons.precision_manufacturing),
  paros('/paros', Icons.build_circle_outlined, Icons.build_circle),
  borradores('/borradores', Icons.description_outlined, Icons.description),
  componentes('/componentes', Icons.settings_outlined, Icons.settings),
  bitacora('/bitacora', Icons.history_toggle_off_outlined, Icons.history_toggle_off),
  historial('/historial', Icons.history_outlined, Icons.history),
  informe('/informe', Icons.description_outlined, Icons.description),
  panel('/panel', Icons.monitor_heart_outlined, Icons.monitor_heart),
  tablero('/tablero', Icons.insights_outlined, Icons.insights),
  buzon('/buzon', Icons.lightbulb_outline, Icons.lightbulb);

  const Destino(this.ruta, this.icono, this.iconoActivo);
  final String ruta;
  final IconData icono, iconoActivo;

  String etiqueta(Textos t) => switch (this) {
        Destino.hoy => t.hoy,
        Destino.maquinas => t.tituloMaquinas,
        Destino.paros => t.tituloParos,
        Destino.borradores => t.tituloBorradores,
        Destino.componentes => t.tituloComponentes,
        Destino.bitacora => t.tituloBitacora,
        Destino.historial => t.tituloHistorial,
        Destino.informe => t.tituloInforme,
        Destino.panel => t.tituloPanel,
        Destino.tablero => t.tituloTablero,
        Destino.buzon => t.tituloBuzon,
      };

  /// La barra inferior de 3–5 destinos no tiene espacio para los nombres largos: a 1080 px
  /// «Componentes» se partía en «Componente s» (UX-01). El riel y el cajón conservan la
  /// etiqueta oficial; aquí solo se acorta, sin cambiar la ruta ni el significado.
  String etiquetaCompacta(Textos t) => switch (this) {
        Destino.hoy => t.hoy,
        Destino.maquinas => t.tituloMaquinas,
        Destino.paros => t.tituloParos,
        Destino.borradores => t.tituloBorradores,
        Destino.componentes => t.tituloComponenteCompacto,
        Destino.bitacora => t.tituloBitacoraCompacto,
        Destino.historial => t.tituloHistorialCompacto,
        Destino.informe => t.tituloInformeCompacto,
        Destino.panel => t.tituloPanel,
        Destino.tablero => t.tituloTablero,
        Destino.buzon => t.tituloBuzon,
      };
}

/// Barra inferior / riel: objetivo de DESIGN §3.2 (5 para R-01, 3 para R-04). El resto vive en el cajón.
const _admin = [Destino.hoy, Destino.maquinas, Destino.paros, Destino.borradores, Destino.bitacora];
const _tecnico = [Destino.paros, Destino.historial, Destino.informe];

/// Destinos secundarios: los que no caben en la barra siguen accesibles desde el cajón (DESIGN §3.3).
/// Nunca se repite un destino principal en el cajón.
const _secundariosAdmin = [Destino.componentes, Destino.historial, Destino.informe, Destino.tablero, Destino.buzon];
const _secundariosTecnico = [Destino.maquinas, Destino.bitacora, Destino.buzon];

const _vigilante = [Destino.panel];

const destinosPorRol = <Rol, List<Destino>>{
  Rol.r01: _admin,
  Rol.r02: _admin,
  Rol.r03: _admin,
  Rol.r04: _tecnico,
  Rol.r05: _vigilante,
};

const destinosSecundariosPorRol = <Rol, List<Destino>>{
  Rol.r01: _secundariosAdmin,
  Rol.r02: _secundariosAdmin,
  Rol.r03: _secundariosAdmin,
  Rol.r04: _secundariosTecnico,
  Rol.r05: [],
};

const pantallaInicialPorRol = <Rol, String>{
  Rol.r01: '/hoy',
  Rol.r02: '/hoy',
  Rol.r03: '/hoy',
  Rol.r04: '/paros',
  Rol.r05: '/panel',
};

/// La campana (P7) la ve el Administrador (RF-12), fuera del corte pero sin romper la navegación.
bool tieneCampana(Rol r) => r == Rol.r01 || r == Rol.r02 || r == Rol.r03;

/// Rutas permitidas por rol. Es solo ocultar: el servidor vuelve a decidir (RNF-03).
const rolesPorPrefijo = <String, Set<Rol>>{
  '/hoy': {Rol.r01, Rol.r02, Rol.r03},
  '/maquinas': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/paros': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/borradores': {Rol.r01, Rol.r02, Rol.r03},
  '/alertas': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/plan-mantenimiento': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/componentes': {Rol.r01, Rol.r02, Rol.r03},
  '/bitacora': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/historial': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/informe': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  '/panel': {Rol.r05},
  // RF-35: escriben quienes usan la app en una PYME; R-05 lee desde su panel.
  '/buzon': {Rol.r01, Rol.r02, Rol.r03, Rol.r04},
  // RF-10 (Ola 4): destino secundario del Administrador en el cajón; sin esta entrada la guarda
  // rebota el toque a /maquinas aunque el cajón lo muestre.
  '/tablero': {Rol.r01, Rol.r02, Rol.r03},
  '/notificaciones': {Rol.r01, Rol.r02, Rol.r03},
};

bool rutaPermitida(Rol rol, String ruta) {
  if (ruta == '/sin-acceso') return true;
  for (final e in rolesPorPrefijo.entries) {
    if (ruta == e.key || ruta.startsWith('${e.key}/')) return e.value.contains(rol);
  }
  return false; // denegar por defecto
}
