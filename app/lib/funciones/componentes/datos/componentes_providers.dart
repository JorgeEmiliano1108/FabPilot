import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// Catálogo de Componentes, Repuestos, Manuales e Ingestas (RF-26 a RF-29). La página no habla con el repositorio de datos (DT-106).
final componentesProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).componentes());
final repuestosProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).repuestos());
/// Sin el reintento automático de Riverpod: `ClienteApi` ya reintenta las lecturas, y la pantalla ofrece «Reintentar».
final manualesProvider =
    FutureProvider((ref) => ref.watch(repositorioApiProvider).manuales(), retry: (_, _) => null);
final ingestasProvider = FutureProvider((ref) => ref.watch(repositorioApiProvider).ingestas());

/// Escrituras del catálogo y de la revisión de Manuales. El servidor decide el rol de cada una.
class AccionesDelCatalogo {
  AccionesDelCatalogo(this._ref);
  final Ref _ref;
  RepositorioApi get _repo => _ref.read(repositorioApiProvider);

  Future<IngestaItem> crearIngesta({required String url, required String marca, required String modelo}) =>
      _repo.crearIngesta(url: url, marca: marca, modelo: modelo);
  Future<IngestaItem> vistaPreviaIngesta(int id) => _repo.vistaPreviaIngesta(id);
  Future<List<TareaExtraidaItem>> tareasDeIngesta(int id) => _repo.tareasDeIngesta(id);
  Future<void> guardarTareasIngesta(int id, List<TareaExtraidaItem> tareas) => _repo.guardarTareasIngesta(id, tareas);
  Future<ConsultaBorrador> consultarBorrador(int id, String pregunta) => _repo.consultarBorrador(id, pregunta);
  Future<void> decidirManual(int id, {required bool aprobar}) => _repo.decidirManual(id, aprobar: aprobar);

  Future<void> crearRepuesto({required String nombre, required String tipo, required String fuente}) =>
      _repo.crearRepuesto(nombre: nombre, tipo: tipo, fuente: fuente);
  Future<void> editarRepuesto(int id, {required String nombre, required String tipo, required String fuente}) =>
      _repo.editarRepuesto(id, nombre: nombre, tipo: tipo, fuente: fuente);
  Future<void> desactivarRepuesto(int id) => _repo.desactivarRepuesto(id);

  Future<void> crearComponente({required String nombre, required String tipo, required String fuente}) =>
      _repo.crearComponente(nombre: nombre, tipo: tipo, fuente: fuente);
  Future<void> editarComponente(int id, {required String nombre, required String tipo, required String fuente}) =>
      _repo.editarComponente(id, nombre: nombre, tipo: tipo, fuente: fuente);
  Future<void> desactivarComponente(int id) => _repo.desactivarComponente(id);
}

final accionesDelCatalogoProvider = Provider((ref) => AccionesDelCatalogo(ref));
