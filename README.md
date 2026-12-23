# Automações SAP GUI

Interface web para a equipe executar rotinas em massa no SAP a partir de uma planilha, com fila, validação e auditoria. Python, Streamlit e SAP GUI Scripting.

> Versão pública, revista e sem marca, de um projeto que desenvolvi. Nomes, unidades e dados são fictícios.

## Fluxo

```mermaid
flowchart LR
    Planilha --> Validacao[Valida colunas e campos vazios]
    Validacao --> Fila[Espera a vez]
    Fila --> SAP[Abre a sessão e roda o script]
    SAP --> Auditoria[(Quem, o quê, quando e resultado)]
```

## Decisões técnicas

- **Um motor, várias rotinas.** Cada rotina é um item em [`rotinas.py`](sap_rpa/rotinas.py), com título, script e colunas. Criar outra não duplica código.
- **Uma execução por vez.** O SAP GUI não aceita dois robôs na mesma máquina, então uma trava em arquivo organiza a fila.
- **Sessão sempre fechada.** Um gerenciador de contexto encerra a conexão aberta pelo robô, mesmo com erro, sem derrubar outras janelas do SAP.
- **Falha também é auditada.** O registro nasce antes da execução e termina como sucesso ou falha.
- **Testável sem SAP.** As dependências do Windows são injetadas, e os testes rodam em qualquer sistema.

## Como rodar

Exige Windows com SAP GUI e o scripting ativado, de preferência em um ambiente de testes.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python criar_usuario.py seu_login
streamlit run app.py
```

Os scripts `.vbs` não acompanham o projeto. Veja [`scripts/LEIA-ME.md`](scripts/LEIA-ME.md).

Testes: `pip install -r requirements-dev.txt` e `pytest`.

## Limitações

- Todos usam o mesmo usuário do SAP. A auditoria de quem pediu fica neste sistema.
- Se o script falhar no meio, as linhas já lançadas permanecem no SAP.
- Esta versão foi reestruturada e testada com o SAP simulado, não em um SAP real.
