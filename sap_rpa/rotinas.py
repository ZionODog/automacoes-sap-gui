"""Catálogo de rotinas. Para criar outra, acrescente um item aqui e o script .vbs."""
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Rotina:
    titulo: str
    script: str
    colunas: tuple[str, ...]

    def validar(self, planilha: pd.DataFrame) -> list[str]:
        faltando = [c for c in self.colunas if c not in planilha.columns]
        if faltando:
            return [f"Colunas ausentes: {', '.join(faltando)}"]
        if planilha.empty:
            return ["A planilha está vazia."]
        erros = []
        for coluna in self.colunas:
            texto = planilha[coluna].astype("string").str.strip()
            vazias = planilha.index[texto.isna() | (texto == "")]
            if len(vazias):
                linhas = ", ".join(str(i + 2) for i in vazias[:5])  # +2: cabeçalho e base 1
                erros.append(f"'{coluna}' vazia na(s) linha(s) {linhas}")
        return erros


ROTINAS = {
    "nota_fiscal": Rotina("Lançar notas fiscais (J1B1N)", "j1b1n.vbs",
                          ("Empresa", "Parceiro", "Numero NF", "Serie", "Material", "Quantidade", "Valor")),
    "ordem_producao": Rotina("Criar ordens de produção (CO01)", "co01.vbs",
                             ("Material", "Centro", "Quantidade", "Data")),
    "posicao_deposito": Rotina("Criar posições de depósito (LS01N)", "ls01n.vbs",
                               ("Deposito", "Tipo", "Posicao")),
    "pedido_compra": Rotina("Criar pedidos de compra (ME21N)", "me21n.vbs",
                            ("Fornecedor", "Material", "Quantidade", "Centro")),
}
