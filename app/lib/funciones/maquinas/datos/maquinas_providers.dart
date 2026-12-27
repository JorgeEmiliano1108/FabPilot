import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/repositorio_api.dart';

/// Dueño único del listado de Máquinas de la PYME (RF-02, RF-03).
/// Vive en `datos/`, no en la pantalla: Hoy, Hub, Paros, Historial, Bitácora e Informe
/// lo consumen sin acoplarse a la capa de presentación de Máquinas.
final panelProvider = FutureProvider(
  (ref) => ref.watch(repositorioApiProvider).panel(),
);

/// Alta de una Máquina por R-04 (ADR 0038). La página no habla con el repositorio de datos (DT-106).
final crearMaquinaProvider = Provider<
    Future<void> Function({
      required String nombre,
      required String numeroSerie,
      required String marca,
      required String modelo,
      required String fechaCompra,
      double? umbral,
      double? costoHoraParo,
    })>(
  (ref) => ({required nombre, required numeroSerie, required marca, required modelo, required fechaCompra, umbral, costoHoraParo}) async {
    await ref.read(repositorioApiProvider).crearMaquina(
        nombre: nombre, numeroSerie: numeroSerie, marca: marca, modelo: modelo, fechaCompra: fechaCompra, umbral: umbral, costoHoraParo: costoHoraParo);
  },
);
