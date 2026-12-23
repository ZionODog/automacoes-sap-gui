"""Abre e fecha uma sessão do SAP GUI (Windows, com SAP GUI Scripting ativo)."""
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass


class ErroSap(RuntimeError):
    pass


@dataclass(frozen=True)
class Credenciais:
    usuario: str
    senha: str
    mandante: str
    idioma: str = "PT"

    def __repr__(self) -> str:
        return f"Credenciais(usuario={self.usuario!r})"


def _obter_sapgui():
    import win32com.client  # só existe no Windows

    return win32com.client.GetObject("SAPGUI").GetScriptingEngine


class SessaoSap:
    """Uso: `with SessaoSap(...) as sessao:`. A conexão é fechada mesmo se algo falhar."""

    def __init__(self, conexao: str, credenciais: Credenciais, executavel: str = "saplogon.exe",
                 espera: float = 30, obter_sapgui: Callable = _obter_sapgui,
                 iniciar: Callable = subprocess.Popen):
        self._nome, self._cred, self._exe, self._espera = conexao, credenciais, executavel, espera
        self._obter, self._iniciar = obter_sapgui, iniciar
        self._conexao = None

    def _aguardar_sapgui(self):
        """Tenta até o SAP responder, em vez de dormir um tempo fixo."""
        limite = time.monotonic() + self._espera
        while True:
            try:
                return self._obter()
            except Exception as erro:
                if time.monotonic() >= limite:
                    raise ErroSap("O SAP GUI não respondeu a tempo.") from erro
                time.sleep(0.5)

    def __enter__(self):
        self._iniciar(self._exe)
        motor = self._aguardar_sapgui()
        self._conexao = motor.OpenConnection(self._nome, True)
        try:
            sessao = self._conexao.Children(0)
            for campo, valor in {
                "txtRSYST-BNAME": self._cred.usuario, "pwdRSYST-BCODE": self._cred.senha,
                "txtRSYST-MANDT": self._cred.mandante, "txtRSYST-LANGU": self._cred.idioma,
            }.items():
                sessao.findById(f"wnd[0]/usr/{campo}").text = valor
            sessao.findById("wnd[0]").sendVKey(0)
            barra = sessao.findById("wnd[0]/sbar")
            if barra.MessageType in ("E", "A"):
                raise ErroSap(f"Login recusado pelo SAP: {barra.Text}")
            return sessao
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *_) -> None:
        # Fecha só a conexão aberta aqui, sem derrubar outras janelas do SAP.
        if self._conexao is not None:
            self._conexao.CloseConnection()
            self._conexao = None
