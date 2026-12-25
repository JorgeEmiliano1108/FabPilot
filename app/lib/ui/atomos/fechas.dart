import 'package:flutter/material.dart';

/// Marca ISO 8601 del servidor (con zona) escrita en hora del teléfono. Si no se entiende, se deja como llegó.
String fechaHoraLocal(BuildContext context, String iso) {
  final fecha = DateTime.tryParse(iso)?.toLocal();
  if (fecha == null) return iso;
  final material = MaterialLocalizations.of(context);
  return '${material.formatShortDate(fecha)} ${material.formatTimeOfDay(TimeOfDay.fromDateTime(fecha), alwaysUse24HourFormat: true)}';
}
