// Plantillas de pantalla (ADR 0022): reciben un EstadoDePantalla y pintan sus cinco casos. Las páginas solo deciden el caso y el contenido.
import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/estados/estado_de_pantalla.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';
import '../moleculas/moleculas.dart';
import 'cuerpo_segun_estado.dart';

export 'cuerpo_segun_estado.dart';

/// Lista (P2, P3, P5, P7): desplazable, con margen lateral y los cinco estados.
class PlantillaDeLista<T> extends StatelessWidget {
  const PlantillaDeLista({
    super.key,
    required this.estado,
    required this.constructor,
    required this.mensajeVacio,
    required this.iconoVacio,
    this.alReintentar,
    this.physics,
  });
  final EstadoDePantalla<T> estado;
  final Widget Function(T datos) constructor;
  final String mensajeVacio;
  final IconData iconoVacio;
  final VoidCallback? alReintentar;
  final ScrollPhysics? physics;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
        physics: physics,
        child: CuerpoSegunEstado<T>(estado: estado, constructor: constructor, mensajeVacio: mensajeVacio, iconoVacio: iconoVacio, alReintentar: alReintentar),
      );
}

/// Detalle (P4, detalle de borrador): el contenido y, solo con datos, un pie de acciones fijo abajo.
class PlantillaDeDetalle<T> extends StatelessWidget {
  const PlantillaDeDetalle({
    super.key,
    required this.estado,
    required this.constructor,
    required this.mensajeVacio,
    required this.iconoVacio,
    this.alReintentar,
    this.pie,
  });
  final EstadoDePantalla<T> estado;
  final Widget Function(T datos) constructor;
  final String mensajeVacio;
  final IconData iconoVacio;
  final VoidCallback? alReintentar;
  final Widget? pie;

  @override
  Widget build(BuildContext context) => Column(children: [
        Expanded(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(Tokens.margenLateral),
            child: CuerpoSegunEstado<T>(estado: estado, constructor: constructor, mensajeVacio: mensajeVacio, iconoVacio: iconoVacio, alReintentar: alReintentar),
          ),
        ),
        if (pie != null && estado is ConDatos<T>) SafeArea(top: false, child: Padding(padding: const EdgeInsets.all(Tokens.margenLateral), child: pie)),
      ]);
}

/// Formulario (P1, P3, P8): un error general arriba, campos en una columna sin pasos (CQ-04) y, abajo, la acción principal y «Cancelar»
/// separadas 16 dp. Con `enviando`, la acción muestra su indicador y no responde.
class PlantillaDeFormulario extends StatelessWidget {
  const PlantillaDeFormulario({
    super.key,
    required this.campos,
    required this.accion,
    required this.alEnviar,
    this.alCancelar,
    this.enviando = false,
    this.error,
    this.planta = false,
  });
  final List<Widget> campos;
  final String accion;
  final VoidCallback alEnviar;
  final VoidCallback? alCancelar;
  final bool enviando, planta;
  final String? error;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Column(children: [
      if (error != null) BannerDeEstado(tipo: TipoDeBanner.advertencia, mensaje: error!),
      Expanded(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(Tokens.margenLateral),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            for (final c in campos) Padding(padding: const EdgeInsets.only(bottom: Tokens.e4), child: c),
          ]),
        ),
      ),
      SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.all(Tokens.margenLateral),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            BotonPrincipal(texto: accion, alPulsar: alEnviar, cargando: enviando, planta: planta),
            if (alCancelar != null) ...[
              const SizedBox(height: Tokens.e4),
              BotonSecundario(texto: t.cancelar, alPulsar: enviando ? null : alCancelar, planta: planta),
            ],
          ]),
        ),
      ),
    ]);
  }
}
