// Importación condicional: en web se usa un reemplazo sin Drift (D-09); en Android, la base cifrada.
export 'base_local_web.dart' if (dart.library.io) 'base_local_nativa.dart';
