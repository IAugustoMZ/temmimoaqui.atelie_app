import tempfile
from pathlib import Path

from atelie.data.database import Banco
from atelie.data.materia_prima_repo import MateriaPrimaRepo
from atelie.data.migrator import migrar
from atelie.services.materia_prima_service import MateriaPrimaService


def banco_temporario():
    caminho = Path(tempfile.mkdtemp()) / "teste.db"
    migrar(caminho)
    banco = Banco(caminho)
    return caminho, banco, MateriaPrimaService(MateriaPrimaRepo(banco))
