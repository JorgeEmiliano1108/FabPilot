// RF-04: solo R-01 registra máquinas. El formulario valida en cliente y muestra el `detail` del servidor (RFC 9457).
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as h;
import 'package:http/testing.dart';
import 'package:mantenimiento_predictivo/app.dart';
import 'package:mantenimiento_predictivo/funciones/paros/datos/repositorio_local_provider.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/repositorio_api.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/almacen_de_tokens.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/autenticacion.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/sesion.dart';
import 'package:mantenimiento_predictivo/ui/atomos/chip_de_estado.dart';

import '../../ayudas.dart';

class RepoMaquinasFalso extends RepositorioApi {
  RepoMaquinasFalso({this.errorCrear})
      : _panel = [
          const MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
        ],
        super(_api());

  static ClienteApi _api() => ClienteApi(
        base: 'https://proxy:8443', tokens: AlmacenEnMemoria(), alVencerSesion: () {}, alCambiarConexion: (_) {},
        cliente: MockClient((_) async => h.Response('{}', 200)),
      );

  List<MaquinaPanel> _panel;
  Object? errorCrear;
  final creadas = <Map<String, Object?>>[];

  @override
  Future<List<MaquinaPanel>> panel() async => List.unmodifiable(_panel);

  @override
  Future<MaquinaCreada> crearMaquina({
    required String nombre, required String numeroSerie, required String marca,
    required String modelo, required String fechaCompra, double? umbral,
  }) async {
    final e = errorCrear;
    if (e != null) throw e;
    creadas.add({
      'nombre': nombre, 'numero_serie': numeroSerie, 'marca': marca,
      'modelo': modelo, 'fecha_compra': fechaCompra, 'umbral': umbral,
    });
    _panel = [
      ..._panel,
      MaquinaPanel(id: 8, nombre: nombre, marca: marca, modelo: modelo, umbral: umbral ?? 0.70, nivelDeRiesgo: 'bajo'),
    ];
    return MaquinaCreada(id: 8, nombre: nombre, umbral: umbral ?? 0.70);
  }
}

class RepoModoBasico extends RepoMaquinasFalso {
  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(
          id: 7, nombre: 'Taladro 01', marca: 'Bosch', modelo: 'GBM', umbral: 0.7,
          nivelDeRiesgo: 'sin_dato', modo: 'basico',
        ),
      ];
}

Future<void> montarMaquinas(WidgetTester t, Rol rol, RepoMaquinasFalso repo) async {
  t.view.physicalSize = const Size(412, 915);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(retry: (_, _) => null, overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    repositorioApiProvider.overrideWithValue(repo),
    servicioDeAutenticacionProvider.overrideWithValue(ServicioFalso()),
  ]);
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier).iniciar(rol: rol, nombre: 'Prueba', nombrePyme: pyme);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  GoRouterAyuda.de(t).go('/maquinas');
  await t.pumpAndSettle();
}

Finder campo(String etiqueta) => find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == etiqueta);

Future<void> llenarFormulario(WidgetTester t, {String umbral = '0.8', String fecha = '2026-11-27'}) async {
  await t.enterText(campo('Nombre'), 'Prensa 200T');
  await t.enterText(campo('Número de serie'), 'SN-2026-0042');
  await t.enterText(campo('Marca'), 'Haas');
  await t.enterText(campo('Modelo'), 'VF-3');
  await t.enterText(campo('Fecha de compra'), fecha);
  await t.enterText(campo('Umbral'), umbral);
}

void main() {
  testWidgets('R-01 registra una máquina y la lista se recarga con la nueva', (t) async {
    final repo = RepoMaquinasFalso();
    await montarMaquinas(t, Rol.r01, repo);
    expect(find.text('Registrar máquina'), findsOneWidget);
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    expect(campo('Nombre'), findsOneWidget);
    expect(campo('Número de serie'), findsOneWidget);
    await llenarFormulario(t);
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    expect(repo.creadas, [
      {
        'nombre': 'Prensa 200T', 'numero_serie': 'SN-2026-0042', 'marca': 'Haas',
        'modelo': 'VF-3', 'fecha_compra': '2026-11-27', 'umbral': 0.8,
      },
    ]);
    expect(find.text('Prensa 200T'), findsOneWidget);
    expect(find.text('Registrar máquina'), findsOneWidget);
  });

  testWidgets('R-04 ve Máquinas pero no el botón de registro', (t) async {
    await montarMaquinas(t, Rol.r04, RepoMaquinasFalso());
    expect(find.text('Torno CNC 03'), findsOneWidget);
    expect(find.text('Registrar máquina'), findsNothing);
  });

  testWidgets('el formulario explica fecha y umbral en lenguaje de planta', (t) async {
    await montarMaquinas(t, Rol.r01, RepoMaquinasFalso());
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    expect(find.text('Ej. 2026-10-25'), findsOneWidget);
    expect(find.text('Entre 0 y 1 (ej. 0.70). Opcional: sin él el servidor usa 0.70.'), findsOneWidget);
  });

  testWidgets('en Modo Básico se registra sin umbral y el servidor lo fija', (t) async {
    final repo = RepoMaquinasFalso();
    await montarMaquinas(t, Rol.r01, repo);
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    await llenarFormulario(t, umbral: '');
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();

    expect(repo.creadas.single['umbral'], isNull);
    expect(find.text('Prensa 200T'), findsOneWidget);
  });

  testWidgets('una máquina sin sensores se muestra como Modo Básico, no como error', (t) async {
    await montarMaquinas(t, Rol.r01, RepoModoBasico());

    expect(find.text('Modo Básico'), findsWidgets);
    expect(find.widgetWithText(ChipDeEstado, 'Sin dato'), findsNothing);
    expect(
      find.text('Modo Básico: Mantenimiento por fecha de compra. Conecta sensores para activar la IA predictiva.'),
      findsOneWidget,
    );
  });

  testWidgets('un 400 del servidor muestra su detail en lenguaje humano', (t) async {
    final repo = RepoMaquinasFalso(errorCrear: ErrorDelServidor(400, 'El número de serie ya está registrado.'));
    await montarMaquinas(t, Rol.r01, repo);
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    await llenarFormulario(t);
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    expect(find.text('El número de serie ya está registrado.'), findsOneWidget);
    expect(repo.creadas, isEmpty);
  });

  testWidgets('el formulario valida en cliente antes de llamar al repositorio', (t) async {
    final repo = RepoMaquinasFalso();
    await montarMaquinas(t, Rol.r01, repo);
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    expect(repo.creadas, isEmpty);
    expect(find.textContaining('Escribe'), findsWidgets);

    await llenarFormulario(t, umbral: '1.5');
    await t.tap(find.text('Registrar máquina'));
    await t.pumpAndSettle();
    expect(repo.creadas, isEmpty);
    expect(find.text('El umbral debe estar entre 0 y 1.'), findsOneWidget);
  });
}
