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

/// Lista perezosa: para listas que crecen (historial, bitácora, notificaciones…) solo
/// construye las filas visibles. `PlantillaDeLista` sigue sirviendo para contenido
/// arbitrario; esta variante fija el caso común «una fila por elemento».
class ListaPerezosa<E> extends StatelessWidget {
  const ListaPerezosa({
    super.key,
    required this.estado,
    required this.itemBuilder,
    required this.mensajeVacio,
    required this.iconoVacio,
    this.alReintentar,
    this.padding = EdgeInsets.zero,
    this.separacion = Tokens.e3,
    this.encabezado = const [],
  });
  final EstadoDePantalla<List<E>> estado;
  final Widget Function(BuildContext context, E elemento) itemBuilder;
  final String mensajeVacio;
  final IconData iconoVacio;
  final VoidCallback? alReintentar;
  final EdgeInsets padding;
  final double separacion;

  /// Widgets fijos que se desplazan junto con las filas (selectores, filtros, avisos).
  final List<Widget> encabezado;

  Widget _lista(BuildContext context, List<E> datos) => ListView.builder(
        padding: padding,
        itemCount: encabezado.length + datos.length,
        itemBuilder: (context, i) {
          if (i < encabezado.length) return encabezado[i];
          return Padding(
            padding: EdgeInsets.only(bottom: separacion),
            child: itemBuilder(context, datos[i - encabezado.length]),
          );
        },
      );

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return switch (estado) {
      ConDatos(:final datos) => _lista(context, datos),
      // Los datos guardados también se pintan en perezoso; el aviso de antigüedad va arriba.
      SinConexion(:final guardados, :final actualizadoEn) => Column(children: [
          ...encabezado,
          BannerDeDatosGuardados(actualizadoEn: actualizadoEn),
          if (guardados != null)
            Expanded(child: _lista(context, guardados))
          else
            EstadoVacio(icono: Icons.cloud_off, mensaje: t.sinDatosGuardados),
        ]),
      _ => SingleChildScrollView(
          child: Column(children: [
            ...encabezado,
            CuerpoSegunEstado<List<E>>(
              estado: estado,
              constructor: (_) => const SizedBox.shrink(),
              mensajeVacio: mensajeVacio,
              iconoVacio: iconoVacio,
              alReintentar: alReintentar,
            ),
          ]),
        ),
    };
  }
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

/// DESIGN §3.4: en ventanas anchas, las pantallas de una columna no estiran campos ni botones.
class AnchoDeLectura extends StatelessWidget {
  const AnchoDeLectura({super.key, required this.child});
  final Widget child;

  static const clave = Key('ancho-de-lectura');

  @override
  Widget build(BuildContext context) => Align(
        alignment: Alignment.topCenter,
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 720),
          child: SizedBox(key: clave, width: double.infinity, child: child),
        ),
      );
}
