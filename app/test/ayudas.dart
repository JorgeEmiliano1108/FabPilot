import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/datos/demo/api_demo.dart';
import 'package:mantenimiento_predictivo/nucleo/demo/modelos.dart';
import 'package:mantenimiento_predictivo/datos/demo/proveedores.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/reloj.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';

const pyme = 'Metalmecánica del Bajío S.A. de C.V.';

/// Datos ficticios para las pruebas de widget: nunca hay red y las pantallas siempre tienen algo que mostrar.
class ApiDemoFalsa implements ApiDemo {
  int decisiones = 0;
  bool? ultimaAprobar;
  final maquina = const MaquinaDemo(id: 1, nombre: 'Torno CNC 03', umbral: 0.70, puntajeRiesgo: 0.82, alertaActiva: 1);
  @override
  Future<List<MaquinaDemo>> maquinas() async => [maquina];
  @override
  Future<List<ParoDemo>> paros() async => [
        ParoDemo(id: 1, maquinaId: 1, maquinaNombre: maquina.nombre, inicio: DateTime(2026, 11, 20, 8), fin: DateTime(2026, 11, 20, 11),
            tipo: 'no_planificado', causa: 'Desgaste del rodamiento del husillo', abierto: false, duracionHoras: 3),
      ];
  @override
  Future<AlertaDemo> alerta(int id) async => AlertaDemo(
        id: id, codigo: 'A-001', maquinaId: 1, maquinaNombre: maquina.nombre, puntaje: 0.82, umbral: 0.70,
        fecha: DateTime(2026, 11, 20, 8), estado: 'completa',
        diagnostico: const DiagnosticoDemo(causaProbable: 'Desgaste del rodamiento del husillo', estado: 'completa'),
        evidencias: const [EvidenciaDemo(id: 1, tipo: 'lectura', referencia: 'L-20481', detalle: 'Vibración 4.2 mm/s')],
        repuesto: const RepuestoDemo(id: 1, codigo: 'R-6205', nombre: 'Rodamiento 6205-2RS', precio: 1250, cantidad: 2),
        cantidadSugerida: 2, borradorId: 1, dentroDelLimite: true,
      );
  @override
  Future<List<BorradorDemo>> borradores() async => [_borrador()];
  @override
  Future<BorradorDemo> borrador(int id) async => _borrador(id: id);
  @override
  Future<BorradorDemo> decidir(int id, {required bool aprobar, String? motivo}) async {
    decisiones++;
    ultimaAprobar = aprobar;
    return _borrador(id: id, estado: aprobar ? 'aprobado' : 'rechazado');
  }
  @override
  Future<TableroDemo> tablero({int? maquina, String? mes}) async => TableroDemo(
        sinDatos: false, mes: mes ?? '2026-11', maquina: maquina, horas: 7, horasAnterior: 5, precisionAlertas: 85,
        mtbf: 120, mttr: 2.5, disponibilidad: 96, diasAlertaRepuesto: 1.5, aprobadosSinEdicion: 50,
        tendencia: const [TendenciaDemo(mes: '2026-10', horas: 5), TendenciaDemo(mes: '2026-11', horas: 7)],
      );
  BorradorDemo _borrador({int id = 1, String estado = 'pendiente'}) => BorradorDemo(
        id: id, maquinaNombre: maquina.nombre, descripcion: 'Rodamiento 6205-2RS', cantidad: 2, monto: 2500,
        estado: estado, editado: false, creadoEn: DateTime(2026, 11, 20, 7), alertaId: 1, repuestoNombre: 'Rodamiento 6205-2RS',
      );
}

/// Servicio de autenticación de prueba: no toca la red. Solo la contraseña indicada reautentica (DT-50) y registra los cierres de sesión.
class ServicioFalso implements ServicioDeAutenticacion {
  ServicioFalso({this.contrasenaCorrecta = 'contrasena'});
  final String contrasenaCorrecta;
  int cierres = 0;
  /// Acceso (P1): lo que se intentó, el error que debe lanzar y, si se fija, una espera que deja la petición «en curso».
  final intentos = <(String, String)>[];
  Object? errorAlIniciar;
  Completer<void>? esperaAlIniciar;
  void Function(String correo)? alIniciar;
  /// Lo fija `montar`: cierra la sesión en el contenedor, como hace el servicio real tras llamar al servidor.
  void Function()? alCerrar;
  @override
  Future<void> iniciar(String correo, String contrasena) async {
    intentos.add((correo, contrasena));
    await esperaAlIniciar?.future;
    final e = errorAlIniciar;
    if (e != null) throw e;
    alIniciar?.call(correo);
  }
  @override
  Future<bool> reautenticar(String contrasena) async => contrasena == contrasenaCorrecta;
  @override
  Future<void> cerrar() async {
    cierres++;
    alCerrar?.call();
  }
}

/// Monta la app con una sesión ya iniciada del rol dado y un tamaño de pantalla (dp).
Future<ProviderContainer> montar(WidgetTester t, Rol rol,
    {Size tam = const Size(412, 915), ServicioDeAutenticacion? servicio, ApiDemoFalsa? api}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final falso = servicio ?? ServicioFalso();
  // Las pruebas de widgets no abren la base cifrada (necesita el almacén seguro del sistema); eso lo cubre test/datos.
  final c = ProviderContainer(overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    servicioDeAutenticacionProvider.overrideWithValue(falso),
    apiDemoProvider.overrideWithValue(api ?? ApiDemoFalsa()),
  ]);
  if (falso is ServicioFalso) falso.alCerrar = () => c.read(sesionProvider.notifier).cerrar();
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier).iniciar(rol: rol, nombre: 'Usuario de prueba', nombrePyme: pyme);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  return c;
}

/// Acceso al GoRouter montado, para dirigir rutas en las pruebas.
class GoRouterAyuda {
  static GoRouter de(WidgetTester t) => GoRouter.of(t.element(find.byType(Scaffold).first));
}

/// Monta la app SIN sesión, en P1. Al acceder con éxito, el servicio falso abre la sesión con `rolAlEntrar` (como el real tras `/auth/yo/`).
Future<ProviderContainer> montarSinSesion(WidgetTester t,
    {required ServicioFalso servicio, Rol rolAlEntrar = Rol.r04, DateTime? ahora, Size tam = const Size(412, 915), double escala = 1}) async {
  t.view.physicalSize = tam;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    servicioDeAutenticacionProvider.overrideWithValue(servicio),
    apiDemoProvider.overrideWithValue(ApiDemoFalsa()),
    if (ahora != null) relojProvider.overrideWithValue(() => ahora),
  ]);
  addTearDown(c.dispose);
  servicio.alIniciar = (correo) => c.read(sesionProvider.notifier).iniciar(rol: rolAlEntrar, nombre: 'Laura Ríos', nombrePyme: pyme, correo: correo);
  await t.pumpWidget(UncontrolledProviderScope(
    container: c,
    child: MediaQuery.withClampedTextScaling(minScaleFactor: escala, maxScaleFactor: escala, child: const AplicacionMantenimiento()),
  ));
  await t.pumpAndSettle();
  return c;
}
