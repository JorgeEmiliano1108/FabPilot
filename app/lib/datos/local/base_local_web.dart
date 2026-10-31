import '../../funciones/paros/dominio/puertos.dart';
import 'clave_de_cifrado.dart';

/// En web NO se guardan datos operativos (D-09, Matriz §6.5): no hay repositorio local. Este archivo no importa Drift ni SQLite.
Future<RepositorioLocalDeParos?> abrirRepositorioLocal(ProveedorDeClave claves) async => null;
