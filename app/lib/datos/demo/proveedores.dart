import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../nucleo/red/cliente_api.dart';
import 'api_demo.dart';
import '../../nucleo/demo/modelos.dart';

/// Punto único de datos de la demo. Las pruebas de widget lo sustituyen por una implementación falsa.
final apiDemoProvider = Provider<ApiDemo>((ref) => ApiDemoReal(ref.watch(clienteApiProvider)));

final maquinasDemoProvider = FutureProvider.autoDispose<List<MaquinaDemo>>((ref) => ref.watch(apiDemoProvider).maquinas());

final parosDemoProvider = FutureProvider.autoDispose<List<ParoDemo>>((ref) => ref.watch(apiDemoProvider).paros());

final alertaDemoProvider = FutureProvider.autoDispose.family<AlertaDemo, int>((ref, id) => ref.watch(apiDemoProvider).alerta(id));

final borradoresDemoProvider = FutureProvider.autoDispose<List<BorradorDemo>>((ref) => ref.watch(apiDemoProvider).borradores());

final borradorDemoProvider = FutureProvider.autoDispose.family<BorradorDemo, int>((ref, id) => ref.watch(apiDemoProvider).borrador(id));

final tableroDemoProvider = FutureProvider.autoDispose.family<TableroDemo, ({int? maquina, String? mes})>(
  (ref, filtro) => ref.watch(apiDemoProvider).tablero(maquina: filtro.maquina, mes: filtro.mes),
);
