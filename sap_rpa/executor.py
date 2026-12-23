"""Executa uma rotina: valida, espera a vez, roda o script e registra a auditoria."""
import subprocess
import tempfile
from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path

import pandas as pd
from filelock import FileLock, Timeout

from .auditoria import Banco
from .rotinas import Rotina


class ErroExecucao(RuntimeError):
    pass


class Executor:
    def __init__(self, banco: Banco, pasta_scripts: Path, abrir_sessao: Callable[[], AbstractContextManager],
                 trava: Path, rodar: Callable = subprocess.run, tempo_limite: int = 1800):
        self._banco, self._scripts, self._abrir = banco, pasta_scripts, abrir_sessao
        self._trava, self._rodar, self._tempo = FileLock(trava), rodar, tempo_limite

    def executar(self, rotina: Rotina, planilha: pd.DataFrame, usuario: str, espera_fila: float = 600) -> None:
        erros = rotina.validar(planilha)
        if erros:
            raise ErroExecucao("; ".join(erros))
        script = self._scripts / rotina.script
        if not script.is_file():
            raise ErroExecucao(f"Script {rotina.script} não encontrado.")
        try:
            # O SAP GUI atende um robô por vez: os demais aguardam aqui.
            with self._trava.acquire(timeout=espera_fila):
                self._executar(rotina, script, planilha, usuario)
        except Timeout:
            raise ErroExecucao("Outra rotina ainda está em execução. Tente mais tarde.") from None

    def _executar(self, rotina, script, planilha, usuario) -> None:
        execucao = self._banco.iniciar(usuario, rotina.titulo, len(planilha))
        situacao = "falha"
        try:
            with tempfile.TemporaryDirectory() as pasta:
                entrada = Path(pasta) / "entrada.csv"
                planilha[list(rotina.colunas)].to_csv(entrada, index=False, sep=";", decimal=",", encoding="cp1252")
                with self._abrir():
                    resultado = self._rodar(
                        ["cscript", "//Nologo", str(script), str(entrada)],
                        capture_output=True, text=True, timeout=self._tempo,
                    )
            if resultado.returncode != 0:
                raise ErroExecucao(f"O script falhou: {(resultado.stderr or resultado.stdout).strip()}")
            situacao = "sucesso"
        except subprocess.TimeoutExpired:
            raise ErroExecucao("O script passou do tempo limite.") from None
        finally:
            self._banco.concluir(execucao, situacao)
