import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from sap_rpa.auditoria import Banco
from sap_rpa.executor import ErroExecucao, Executor
from sap_rpa.rotinas import ROTINAS
from sap_rpa.sessao import Credenciais, ErroSap, SessaoSap

RAIZ = Path(__file__).parent
load_dotenv()


@st.cache_resource
def montar() -> tuple[Banco, Executor]:
    banco = Banco(os.getenv("BANCO", "rpa.db"))

    def abrir_sessao():
        return SessaoSap(os.environ["SAP_CONEXAO"], Credenciais(
            os.environ["SAP_USUARIO"], os.environ["SAP_SENHA"], os.environ["SAP_MANDANTE"]))

    return banco, Executor(banco, RAIZ / "scripts", abrir_sessao, RAIZ / "sap.lock")


def tela_login(banco: Banco) -> None:
    with st.form("login"):
        login = st.text_input("Login")
        senha = st.text_input("Senha", type="password")
        if st.form_submit_button("Entrar"):
            if banco.autenticar(login, senha):
                st.session_state.usuario = login
                st.rerun()
            st.error("Login ou senha inválidos.")


def tela_rotinas(executor: Executor) -> None:
    rotina = ROTINAS[st.selectbox("Rotina", ROTINAS, format_func=lambda r: ROTINAS[r].titulo)]
    st.caption("Colunas esperadas: " + ", ".join(rotina.colunas))
    arquivo = st.file_uploader("Planilha", type=["xlsx"])
    if arquivo is None:
        return
    planilha = pd.read_excel(arquivo, dtype=str)
    st.dataframe(planilha)
    erros = rotina.validar(planilha)
    for erro in erros:
        st.error(erro)
    if st.button("Executar", disabled=bool(erros)):
        with st.spinner("Executando no SAP..."):
            try:
                executor.executar(rotina, planilha, st.session_state.usuario)
            except (ErroExecucao, ErroSap) as erro:
                st.error(str(erro))
            else:
                st.success(f"{len(planilha)} linha(s) processada(s).")


st.title("Automações SAP")
banco, executor = montar()
if "usuario" not in st.session_state:
    tela_login(banco)
else:
    st.sidebar.write(f"Usuário: {st.session_state.usuario}")
    if st.sidebar.button("Sair"):
        del st.session_state.usuario
        st.rerun()
    aba_rotinas, aba_historico = st.tabs(["Rotinas", "Histórico"])
    with aba_rotinas:
        tela_rotinas(executor)
    with aba_historico:
        st.dataframe(banco.historico())
