import 'package:flutter_riverpod/flutter_riverpod.dart';

/// La hora actual, inyectable: las pruebas fijan el reloj (por ejemplo, para la hora de desbloqueo de P1).
final relojProvider = Provider<DateTime Function()>((ref) => DateTime.now);
