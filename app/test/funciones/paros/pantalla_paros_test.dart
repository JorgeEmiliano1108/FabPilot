// Interfaz del Técnico: paro abierto persistente con cronómetro, barra fija de
// 56 dp y doble paro prevenido por máquina.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/red/cliente_api.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';
import 'package:mantenimiento_predictivo/nucleo/tema/tokens.dart';
import 'package:mantenimiento_predictivo/ui/atomos/atomos.dart';
import 'package:mantenimiento_predictivo/ui/moleculas/moleculas.dart';

import '../../ayudas.dart';
import '../../ui/banco.dart';

class RepoParos extends RepositorioVacio {
  RepoParos({this.abierto = true, this.porRevisar = false});
  final bool abierto;
  final bool porRevisar;
  final creados = <String>[];
  Object? errorAlCrear;

  @override
  Future<List<MaquinaPanel>> panel() async => [
    MaquinaPanel(
      id: 7,
      nombre: 'Torno CNC 03',
      marca: 'Haas',
      modelo: 'VF-2',
      umbral: 0.7,
      nivelDeRiesgo: 'medio',
      puntaje: 0.5,
    ),
  ];

  @override
  Future<PaginaDeParos> parosPaginados({int? maquinaId, int limite = 100, int offset = 0}) async => PaginaDeParos.todo([
    ParoItem(
      id: 1,
      maquinaId: 7,
      inicio: DateTime.now().subtract(const Duration(minutes: 5)),
      fin: abierto ? null : DateTime.now(),
      tipo: 'no_planificado',
      causa: 'Atasco en husillo',
      requiereRevision: porRevisar,
    ),
  ]);

  @override
  Future<void> crearParo({
    required int maquina,
    required DateTime inicio,
    DateTime? fin,
    required String tipo,
    required String causa,
    String? uuidCliente,
  }) async {
    final error = errorAlCrear;
    if (error != null) throw error;
    creados.add(causa);
  }

  final revisados = <int>[];

  @override
  Future<ParoItem> revisarParo(int id) async {
    revisados.add(id);
    return ParoItem(id: id, maquinaId: 7, inicio: DateTime.now(), tipo: 'no_planificado', causa: 'Atasco en husillo');
  }

  @override
  Future<ParoItem> cerrarParo(int id, DateTime fin) async => ParoItem(
    id: id,
    maquinaId: 7,
    inicio: DateTime.now(),
    fin: fin,
    tipo: 'no_planificado',
    causa: 'Atasco en husillo',
  );
}

void main() {
  testWidgets('el cronómetro del paro abierto avanza con el reloj', (t) async {
    var ahora = DateTime(2026, 12, 8, 10, 0, 0);
    await montarComponente(
      t,
      TarjetaDeParoAbierto(
        paro: ParoItem(
          id: 1,
          maquinaId: 7,
          inicio: ahora.subtract(const Duration(seconds: 5)),
          tipo: 'no_planificado',
          causa: 'Atasco',
        ),
        maquina: 'Torno CNC 03',
        ahora: () => ahora,
        alCerrar: () {},
      ),
      tam: const Size(412, 600),
    );
    expect(find.text('Atasco'), findsOneWidget, reason: 'de un vistazo, por qué está parada');
    expect(find.text('00:00:05'), findsOneWidget);
    ahora = ahora.add(const Duration(seconds: 3));
    await t.pump(const Duration(seconds: 1));
    expect(find.text('00:00:08'), findsOneWidget);
  });

  testWidgets('el paro abierto no queda pegado a la barra superior', (t) async {
    await montar(t, Rol.r04, ruta: '/paros', repositorio: RepoParos());
    final bajoDeLaBarra = t.getBottomLeft(find.byType(AppBar)).dy;
    final tarjeta = t.getTopLeft(find.byType(TarjetaDeParoAbierto)).dy;
    expect(tarjeta - bajoDeLaBarra, greaterThanOrEqualTo(Tokens.e4));
  });

  testWidgets('la acción de registrar vive en una barra fija de 56 dp', (
    t,
  ) async {
    await montar(t, Rol.r04, ruta: '/paros', repositorio: RepoParos());
    final boton = t.getSize(
      find.widgetWithText(BotonPrincipal, 'Registrar paro de línea'),
    );
    expect(boton.height, greaterThanOrEqualTo(56));
    // Sigue visible aunque la lista se desplace.
    await t.drag(find.byType(ListView).first, const Offset(0, -300));
    await t.pumpAndSettle();
    expect(
      find.widgetWithText(BotonPrincipal, 'Registrar paro de línea'),
      findsOneWidget,
    );
  });

  testWidgets('registrar un paro es una pantalla propia, sin barra inferior, y atrás la cierra', (t) async {
    await montar(t, Rol.r04, ruta: '/paros', repositorio: RepoParos(abierto: false));
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();
    expect(find.byType(BackButton), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);
    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.byType(CampoDeTexto), findsNothing);
  });

  testWidgets('propone la máquina del último paro y las causas recientes, y con eso basta para registrar', (t) async {
    final repo = RepoParos(abierto: false);
    await montar(t, Rol.r04, ruta: '/paros', repositorio: repo);
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();
    expect(find.descendant(of: find.byType(SelectorDeMaquina), matching: find.text('Torno CNC 03')), findsOneWidget);
    expect(find.text('La del último paro. Cámbiala si no es esta.'), findsOneWidget);
    final sugerencia = find.widgetWithText(OutlinedButton, 'Atasco en husillo');
    expect(t.getSize(sugerencia).height, greaterThanOrEqualTo(Tokens.objetivoMinimo));
    await t.tap(sugerencia);
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();
    expect(repo.creados, ['Atasco en husillo']);
    expect(find.byType(NavigationBar), findsOneWidget, reason: 'vuelve a la lista');
  });

  testWidgets('no propone una máquina que ya tiene un paro abierto', (t) async {
    await montar(t, Rol.r04, ruta: '/paros', repositorio: RepoParos());
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();
    expect(find.descendant(of: find.byType(SelectorDeMaquina), matching: find.text('Torno CNC 03')), findsNothing);
  });

  testWidgets('no permite un segundo paro abierto en la misma máquina', (
    t,
  ) async {
    final repo = RepoParos();
    await montar(t, Rol.r04, ruta: '/paros', repositorio: repo);
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();

    await t.tap(find.byType(SelectorDeMaquina));
    await t.pumpAndSettle();
    await t.tap(find.text('Torno CNC 03').last);
    await t.pumpAndSettle();
    expect(
      find.textContaining('Ya hay un paro abierto en Torno CNC 03'),
      findsWidgets,
    );

    await t.enterText(find.byType(TextField).last, 'Ruido en husillo');
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();
    expect(repo.creados, isEmpty);
  });

  testWidgets('la causa se corta en el límite de 200 del contrato', (
    t,
  ) async {
    // nucleo.openapi.yaml: causa maxLength 200. El campo lo aplica para no
    // descubrir el límite con un 400 del servidor después de escribir.
    await montar(t, Rol.r04, ruta: '/paros', repositorio: RepoParos());
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();

    final campo = find.byType(TextField).last;
    await t.enterText(campo, 'x' * 250);
    await t.pump();

    expect(t.widget<TextField>(campo).controller!.text.length, 200);
  });

  testWidgets('un error de validación del servidor se pinta junto al campo y no pierde lo escrito', (
    t,
  ) async {
    final repo = RepoParos(abierto: false)
      ..errorAlCrear = ErrorDelServidor(
        400,
        'Revisa los datos.',
        erroresPorCampo: const {
          'causa': ['La causa es demasiado corta.'],
        },
      );
    await montar(t, Rol.r04, ruta: '/paros', repositorio: repo);
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();

    await t.tap(find.byType(SelectorDeMaquina));
    await t.pumpAndSettle();
    await t.tap(find.text('Torno CNC 03').last);
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).last, 'Ruido');
    await t.tap(find.text('Registrar paro de línea'));
    await t.pumpAndSettle();

    expect(find.text('La causa es demasiado corta.'), findsOneWidget);
    expect(find.text('Ruido'), findsOneWidget);
  });

  testWidgets('el Técnico confirma un paro que llegó con el reloj desfasado', (t) async {
    final repo = RepoParos(abierto: false, porRevisar: true);
    await montar(t, Rol.r04, ruta: '/paros', repositorio: repo);
    await t.tap(find.text('Paros').last);
    await t.pumpAndSettle();
    expect(find.text('Por revisar'), findsOneWidget);

    await t.tap(find.text('Confirmar paro'));
    await t.pumpAndSettle();
    expect(repo.revisados, [1]);
  });

}
