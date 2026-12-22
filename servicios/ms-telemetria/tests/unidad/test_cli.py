"""DT-42: la CLI que usa infra/scripts/aislar-pyme.sh. Imprime solo ids, que el script devuelve a `reactivar`."""
from ms_telemetria.adaptadores.salida.memoria import RepositorioDispositivosMemoria
from ms_telemetria.arranque.cli import main


def test_retirar_y_reactivar_imprimen_los_ids_afectados(capsys):
    repo = RepositorioDispositivosMemoria()
    repo.registrar("d-1", 1, 7, "h1")
    repo.registrar("d-2", 1, 8, "h2")

    main(["retirar-de-pyme", "--pyme", "1"], repo)
    assert capsys.readouterr().out == "d-1 d-2\n"
    main(["reactivar", "--pyme", "1", "--id", "d-2"], repo)
    assert capsys.readouterr().out == "d-2\n"
