import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/estados/estado_de_pantalla.dart';
import '../../hoy/datos/hoy_providers.dart';

/// Lo que la pantalla de Paros tiene cargado: una o más páginas de 100 y el total del servidor.
/// Es inmutable a propósito: cada cambio produce una lista nueva que Riverpod compara.
class ListaDeParos {
  const ListaDeParos({required this.items, required this.total, this.cargandoMas = false, this.errorAlCargarMas});

  final List<ParoItem> items;
  final int total;
  final bool cargandoMas;

  /// Mensaje humano del último fallo al ampliar; la página ya cargada no se toca.
  final String? errorAlCargarMas;

  bool get hayMas => items.length < total;

  ListaDeParos copyWith({
    List<ParoItem>? items,
    int? total,
    bool? cargandoMas,
    String? errorAlCargarMas,
    bool limpiarError = false,
  }) =>
      ListaDeParos(
        items: items ?? this.items,
        total: total ?? this.total,
        cargandoMas: cargandoMas ?? this.cargandoMas,
        errorAlCargarMas: limpiarError ? null : (errorAlCargarMas ?? this.errorAlCargarMas),
      );
}

/// Dueño único del estado de los Paros de la app (RF-05, RF-21).
/// Las pantallas solo observan; crear, cerrar y ampliar se resuelven aquí.
class ParosNotifier extends AsyncNotifier<ListaDeParos> {
  @override
  Future<ListaDeParos> build() async {
    final pagina = await ref.watch(repositorioApiProvider).parosPaginados();
    return ListaDeParos(items: pagina.items, total: pagina.total);
  }

  Future<void> crear({
    required int maquina, required DateTime inicio, DateTime? fin,
    required String tipo, required String causa, String? uuidCliente,
  }) async {
    await ref.read(repositorioApiProvider).crearParo(
          maquina: maquina, inicio: inicio, fin: fin, tipo: tipo, causa: causa, uuidCliente: uuidCliente,
        );
    _invalidar();
  }

  /// RF-05: cerrar y volver a leer en una sola operación, para que P3 y RF-21 vean lo mismo.
  Future<void> cerrar(int id, DateTime fin) async {
    await ref.read(repositorioApiProvider).cerrarParo(id, fin);
    _invalidar();
  }

  Future<void> revisar(int id) async {
    await ref.read(repositorioApiProvider).revisarParo(id);
    _invalidar();
  }

  /// Pide la página siguiente y la acumula sin duplicados (un paro creado entre páginas
  /// corre el offset del servidor y puede repetir una fila).
  Future<void> cargarMas() async {
    final actual = state.value;
    if (actual == null || !actual.hayMas || actual.cargandoMas) return;
    state = AsyncData(actual.copyWith(cargandoMas: true, limpiarError: true));
    try {
      final pagina = await ref.read(repositorioApiProvider).parosPaginados(offset: actual.items.length);
      final ids = {for (final p in actual.items) p.id};
      state = AsyncData(ListaDeParos(
        items: [...actual.items, ...pagina.items.where((p) => !ids.contains(p.id))],
        total: pagina.total,
      ));
    } catch (e) {
      state = AsyncData(actual.copyWith(cargandoMas: false, errorAlCargarMas: mensajeHumano(e)));
    }
  }

  Future<void> refrescar() async {
    state = const AsyncLoading<ListaDeParos>();
    state = await AsyncValue.guard(() async {
      final pagina = await ref.read(repositorioApiProvider).parosPaginados();
      return ListaDeParos(items: pagina.items, total: pagina.total);
    });
  }

  /// Una escritura invalida todas las vistas: la de esta pantalla y la página por máquina
  /// del Hub y del Historial. Vuelven a la página 1: un offset viejo salta o repite filas.
  void _invalidar() {
    ref.invalidateSelf(); // `ref.invalidate(parosProvider)` falla aquí: un provider no puede depender de sí mismo
    ref.invalidate(parosDeMaquinaProvider);
    ref.invalidate(hoyProvider);
  }
}

final parosProvider = AsyncNotifierProvider<ParosNotifier, ListaDeParos>(ParosNotifier.new);

/// Página de paros de una máquina (o todas si es null). El servidor filtra: la pantalla no
/// recorta una página que puede estar incompleta.
final parosDeMaquinaProvider =
    FutureProvider.family<PaginaDeParos, int?>((ref, maquinaId) =>
        ref.watch(repositorioApiProvider).parosPaginados(maquinaId: maquinaId));

/// Adapta una página a las plantillas de lista: conserva el caso de la petición y sus filas.
EstadoDePantalla<List<ParoItem>> estadoDePaginaDeParos(AsyncValue<PaginaDeParos> valor) =>
    switch (estadoDesdeAsync(valor)) {
      ConDatos(:final datos) => EstadoDePantalla.desdeLista(datos.items),
      Vacio() => const Vacio(),
      Cargando() => const Cargando(),
      ErrorDePantalla(:final mensaje) => ErrorDePantalla(mensaje),
      SinConexion(:final guardados, :final actualizadoEn) =>
        SinConexion(guardados?.items ?? const <ParoItem>[], actualizadoEn: actualizadoEn),
    };
