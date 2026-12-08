// RF-22: la nota del técnico se escribe en la bitácora y el informe se refresca para mostrarla.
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

import '../../ayudas.dart';

class RepoInformeFalso extends RepositorioApi {
  RepoInformeFalso({this.errorGuardar})
      : super(ClienteApi(
          base: 'https://proxy:8443', tokens: AlmacenEnMemoria(), alVencerSesion: () {}, alCambiarConexion: (_) {},
          cliente: MockClient((_) async => h.Response('{}', 200)),
        ));

  Object? errorGuardar;
  Object? errorInforme;
  String _markdown = '# Informe técnico\n\nDatos sintéticos.';
  final escrituras = <(int, String)>[];

  @override
  Future<List<MaquinaPanel>> panel() async => const [
        MaquinaPanel(id: 7, nombre: 'Torno CNC 03', marca: 'Haas', modelo: 'VF-2', umbral: 0.7, nivelDeRiesgo: 'alto'),
      ];

  @override
  Future<String> informe(int maquinaId) async {
    final e = errorInforme;
    if (e != null) throw e;
    return _markdown;
  }

  @override
  Future<void> escribirBitacora({required int maquina, required String accion}) async {
    final e = errorGuardar;
    if (e != null) throw e;
    escrituras.add((maquina, accion));
    _markdown = '$_markdown\n\n## Nota técnica del técnico\n\n$accion';
  }
}

Future<void> montarInforme(WidgetTester t, RepoInformeFalso repo) async {
  t.view.physicalSize = const Size(412, 915);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final c = ProviderContainer(retry: (_, _) => null, overrides: [
    repositorioLocalProvider.overrideWith((ref) async => null),
    repositorioApiProvider.overrideWithValue(repo),
    servicioDeAutenticacionProvider.overrideWithValue(ServicioFalso()),
  ]);
  addTearDown(c.dispose);
  c.read(sesionProvider.notifier).iniciar(rol: Rol.r04, nombre: 'Prueba', nombrePyme: pyme);
  await t.pumpWidget(UncontrolledProviderScope(container: c, child: const AplicacionMantenimiento()));
  await t.pumpAndSettle();
  GoRouterAyuda.de(t).go('/informe');
  await t.pumpAndSettle();
  await t.tap(find.text('Elige una máquina'));
  await t.pumpAndSettle();
  await t.tap(find.text('Torno CNC 03').last);
  await t.pumpAndSettle();
}

Finder boton(String texto) => find.ancestor(of: find.text(texto), matching: find.byType(FilledButton)).first;

void main() {
  testWidgets('guardar nota escribe en bitácora y refresca el informe con la sección', (t) async {
    final repo = RepoInformeFalso();
    await montarInforme(t, repo);
    await t.tap(find.text('Descargar informe'));
    await t.pumpAndSettle();
    await t.enterText(find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Nota técnica'), 'Revisión de husillo');
    await t.pump();
    expect(t.widget<FilledButton>(boton('Guardar nota')).onPressed, isNotNull);
    await t.tap(find.text('Guardar nota'));
    await t.pumpAndSettle();
    expect(repo.escrituras, [(7, 'Revisión de husillo')]);
    expect(find.textContaining('Nota técnica del técnico'), findsOneWidget);
    expect(find.textContaining('Revisión de husillo'), findsOneWidget);
  });

  testWidgets('campo vacío deshabilita «Guardar nota»; con texto se habilita', (t) async {
    await montarInforme(t, RepoInformeFalso());
    expect(t.widget<FilledButton>(boton('Guardar nota')).onPressed, isNull);
    await t.enterText(find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Nota técnica'), 'Husillo ajustado');
    await t.pump();
    expect(t.widget<FilledButton>(boton('Guardar nota')).onPressed, isNotNull);
  });

  testWidgets('si el informe falla después de guardar, la nota se limpia y no se reenvía', (t) async {
    final repo = RepoInformeFalso()
      ..errorInforme = ErrorDelServidor(500, 'No pudimos actualizar el informe.');
    await montarInforme(t, repo);
    final campo = find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Nota técnica');
    await t.enterText(campo, 'Revisión de husillo');
    await t.pump();
    await t.tap(find.text('Guardar nota'));
    await t.pumpAndSettle();

    expect(repo.escrituras, [(7, 'Revisión de husillo')]);
    expect(find.text('Nota guardada. No pudimos actualizar el informe.'), findsOneWidget);
    expect(t.widget<TextField>(campo).controller!.text, isEmpty);
  });

  testWidgets('la nota admite como máximo 500 caracteres', (t) async {
    await montarInforme(t, RepoInformeFalso());
    final campo = find.byWidgetPredicate((w) => w is TextField && w.decoration?.labelText == 'Nota técnica');
    expect(t.widget<TextField>(campo).maxLength, 500);
  });
}
