"""Pruebas de `infra/render/registros.py` con una API de Render falsa (sin red). Uso: python3 pruebas/render/registros_prueba.py"""
import importlib.util
import pathlib
import unittest

ruta = pathlib.Path(__file__).resolve().parents[2] / "infra/render/registros.py"
spec = importlib.util.spec_from_file_location("registros", ruta)
registros = importlib.util.module_from_spec(spec)
spec.loader.exec_module(registros)


def api_falsa(mensajes, vistas):
    def pedir(camino, parametros=None):
        vistas.append((camino, parametros))
        if camino == "/services/srv-x":
            return {"ownerId": "tea-1"}
        if camino == "/services/srv-x/deploys":
            return [{"deploy": {"id": "dep-1", "status": "update_failed", "commit": {"id": "3c74afbaaaa"},
                                "createdAt": "2026-12-24T05:35:12Z", "finishedAt": "2026-12-24T05:36:23Z"}}]
        # Render entrega lo más nuevo primero.
        return {"hasMore": False, "logs": [{"timestamp": t, "message": m} for t, m in reversed(mensajes)]}
    return pedir


class Informe(unittest.TestCase):
    def test_dice_el_estado_del_ultimo_despliegue_y_sus_lineas_en_orden(self):
        vistas = []
        texto = registros.informe(api_falsa([("t1", "primero"), ("t2", "segundo")], vistas), "srv-x")
        self.assertIn("dep-1 · update_failed · 3c74afb", texto)
        self.assertLess(texto.index("primero"), texto.index("segundo"))
        camino, parametros = vistas[-1]
        self.assertEqual(camino, "/logs")
        self.assertEqual((parametros["ownerId"], parametros["resource"]), ("tea-1", "srv-x"))
        self.assertEqual(parametros["startTime"], "2026-12-24T05:35:12Z")

    def test_no_imprime_secretos(self):
        secretos = ["postgres://u:Hunter2secreto@host/db", "DEMO_CLAVE=Hunter2secreto", "Authorization: Bearer Hunter2secreto",
                    "NIM nvapi-Hunter2secreto", "-----BEGIN PRIVATE " "KEY-----\nHunter2secreto\n-----END PRIVATE " "KEY-----"]
        texto = registros.informe(api_falsa([("t", s) for s in secretos], []), "srv-x")
        self.assertNotIn("Hunter2secreto", texto)


if __name__ == "__main__":
    unittest.main()
