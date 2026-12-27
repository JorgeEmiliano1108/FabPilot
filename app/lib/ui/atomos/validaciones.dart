/// Lo que la app comprueba antes de enviar; el servidor vuelve a validar.
bool esFechaValida(String texto) => esFecha(texto) && !DateTime.parse(texto).isAfter(DateTime.now());

/// AAAA-MM-DD de un día que existe, pasado o futuro.
bool esFecha(String texto) {
  if (!RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(texto)) return false;
  final fecha = DateTime.tryParse(texto);
  // `DateTime` acepta el 30 de febrero y lo corre a marzo: se exige que no cambie.
  return fecha != null && fecha.toIso8601String().startsWith(texto);
}

/// Un monto en pesos, con punto o coma decimal. `null` si no es un número sin signo.
double? leerMonto(String texto) {
  final limpio = texto.trim().replaceAll(',', '.');
  return RegExp(r'^\d{1,9}(\.\d{1,2})?$').hasMatch(limpio) ? double.parse(limpio) : null;
}
