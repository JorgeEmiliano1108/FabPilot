"""C-4 / DT-80: la CLI de alta de dispositivos pasa por el repositorio, no escribe SQL directo (TG-3)."""


class RepoFalso:
    def __init__(self):
        self.llamadas = []

    def registrar(self, dispositivo_id: str, pyme_id: int, maquina_id: int, token_hash: str) -> None:
        self.llamadas.append((dispositivo_id, pyme_id, maquina_id, token_hash))


def test_la_cli_registra_atraves_del_repositorio(monkeypatch):
    from ms_telemetria.arranque import cli

    repo = RepoFalso()
    monkeypatch.setattr("sys.argv", ["cli", "registrar-dispositivo", "--id", "sim-99", "--pyme", "3", "--maquina", "8"])
    monkeypatch.setattr(cli, "repositorio_para_cli", lambda: repo)

    token = cli.main()
    assert token and len(repo.llamadas) == 1
    dispositivo_id, pyme_id, maquina_id, token_hash = repo.llamadas[0]
    assert (dispositivo_id, pyme_id, maquina_id) == ("sim-99", 3, 8)
    assert token_hash and token_hash != token          # en la base solo el hash
