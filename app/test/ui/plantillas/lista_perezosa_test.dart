// Lista perezosa: con muchos elementos solo se construyen las filas visibles,
// y los estados de carga/vacío/error se pintan igual que en el resto de la app.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/estados/estado_de_pantalla.dart';
import 'package:mantenimiento_predictivo/ui/plantillas/plantillas.dart';

import '../banco.dart';

final _cien = List<int>.generate(100, (i) => i);

Widget listaPerezosa(EstadoDePantalla<List<int>> e, {VoidCallback? alReintentar}) => ListaPerezosa<int>(
      estado: e,
      mensajeVacio: 'Sin elementos.',
      iconoVacio: Icons.inbox_outlined,
      alReintentar: alReintentar,
      itemBuilder: (context, i) => SizedBox(height: 48, child: Text('fila $i')),
    );

void main() {
  testWidgets('con cien filas solo construye las visibles', (t) async {
    await montarComponente(t, listaPerezosa(ConDatos(_cien)), tam: const Size(412, 500));

    expect(find.text('fila 0'), findsOneWidget);
    expect(find.text('fila 99'), findsNothing, reason: 'la fila lejana no debe construirse');

    await t.scrollUntilVisible(find.text('fila 99'), 300);
    expect(find.text('fila 99'), findsOneWidget);
  });

  testWidgets('vacío: mensaje y acción de actualizar', (t) async {
    var reintentos = 0;
    await montarComponente(t, listaPerezosa(const Vacio(), alReintentar: () => reintentos++),
        tam: const Size(412, 500));

    expect(find.text('Sin elementos.'), findsOneWidget);
    await t.tap(find.text('Actualizar'));
    expect(reintentos, 1);
  });

  testWidgets('sin datos, el encabezado (selector de máquina) sigue visible', (t) async {
    await montarComponente(
      t,
      ListaPerezosa<int>(
        estado: const Vacio(),
        mensajeVacio: 'Sin elementos.',
        iconoVacio: Icons.inbox_outlined,
        encabezado: const [Text('selector de máquina')],
        itemBuilder: (context, i) => Text('fila $i'),
      ),
      tam: const Size(412, 500),
    );

    expect(find.text('selector de máquina'), findsOneWidget);
    expect(find.text('Sin elementos.'), findsOneWidget);
  });
}
