import subprocess
from contextlib import nullcontext
from types import SimpleNamespace

import pandas as pd
import pytest
from filelock import FileLock

from sap_rpa.auditoria import Banco
from sap_rpa.executor import ErroExecucao, Executor
from sap_rpa.rotinas import ROTINAS, Rotina
from sap_rpa.sessao import Credenciais, ErroSap, SessaoSap

ROTINA = Rotina("Teste", "teste.vbs", ("Material", "Quantidade"))
PLANILHA = pd.DataFrame({"Material": ["001"], "Quantidade": ["10"], "Extra": ["x"]})


@pytest.fixture()
def banco(tmp_path):
    return Banco(tmp_path / "t.db")


def montar(tmp_path, banco, rodar):
    (tmp_path / "teste.vbs").write_text("")
    return Executor(banco, tmp_path, nullcontext, tmp_path / "sap.lock", rodar=rodar)


def test_execucao_com_sucesso(tmp_path, banco):
    vistos = {}

    def rodar(comando, **_):
        vistos["csv"] = open(comando[-1], encoding="cp1252").read().split()
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    montar(tmp_path, banco, rodar).executar(ROTINA, PLANILHA, "ana")
    assert vistos["csv"] == ["Material;Quantidade", "001;10"]  # sem colunas extras, com os zeros
    linha = banco.historico().iloc[0]
    assert (linha.usuario, linha.situacao, linha.linhas) == ("ana", "sucesso", 1)


def _falha(*_, **__):
    return SimpleNamespace(returncode=1, stdout="", stderr="material bloqueado")


def _demora(*_, **__):
    raise subprocess.TimeoutExpired("cscript", 1)


@pytest.mark.parametrize("rodar,mensagem", [(_falha, "material bloqueado"), (_demora, "tempo limite")])
def test_falhas_ficam_na_auditoria(tmp_path, banco, rodar, mensagem):
    with pytest.raises(ErroExecucao, match=mensagem):
        montar(tmp_path, banco, rodar).executar(ROTINA, PLANILHA, "ana")
    assert banco.historico().iloc[0].situacao == "falha"


def test_uma_rotina_por_vez(tmp_path, banco):
    with FileLock(tmp_path / "sap.lock"):
        with pytest.raises(ErroExecucao, match="em execução"):
            montar(tmp_path, banco, _falha).executar(ROTINA, PLANILHA, "ana", espera_fila=0.1)
    assert banco.historico().empty


def test_validacao_da_planilha():
    assert ROTINA.validar(PLANILHA) == []
    assert "Quantidade" in ROTINA.validar(PLANILHA[["Material"]])[0]
    assert ROTINA.validar(PLANILHA.iloc[0:0]) == ["A planilha está vazia."]
    vazia = pd.DataFrame({"Material": ["001", " "], "Quantidade": ["1", "2"]})
    assert ROTINA.validar(vazia) == ["'Material' vazia na(s) linha(s) 3"]
    assert all(r.colunas and r.script.endswith(".vbs") for r in ROTINAS.values())


def test_login(banco):
    banco.criar_usuario("ana", "senha-de-teste")
    assert banco.autenticar("ana", "senha-de-teste")
    assert not banco.autenticar("ana", "errada")
    assert not banco.autenticar("bia", "senha-de-teste")
    with pytest.raises(ValueError):
        banco.criar_usuario("bia", "123")


class SapFalso:
    def __init__(self, tipo="S"):
        self.fechada, self.campos = False, {}
        self.barra = SimpleNamespace(MessageType=tipo, Text="Senha incorreta")

    def OpenConnection(self, *_):
        return self

    def Children(self, _):
        return self

    def findById(self, nome):
        if nome.endswith("sbar"):
            return self.barra
        return self.campos.setdefault(nome, SimpleNamespace(text="", sendVKey=lambda _: None))

    def CloseConnection(self):
        self.fechada = True


def abrir(sap):
    cred = Credenciais("robo", "SEGREDO", "100")
    assert "SEGREDO" not in repr(cred)
    return SessaoSap("DEV", cred, obter_sapgui=lambda: sap, iniciar=lambda _: None)


def test_sessao_fecha_mesmo_com_erro():
    sap = SapFalso()
    with pytest.raises(KeyError), abrir(sap):
        raise KeyError
    assert sap.fechada


def test_login_recusado_fecha_a_conexao():
    sap = SapFalso("E")
    with pytest.raises(ErroSap, match="Senha incorreta"), abrir(sap):
        pass
    assert sap.fechada
