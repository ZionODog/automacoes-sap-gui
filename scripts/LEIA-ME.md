# Scripts do SAP

Os `.vbs` não acompanham o repositório, porque o mapeamento das telas muda em
cada empresa. Grave os seus em **SAP GUI > Personalizar layout local > Gravação
e reprodução de scripts**, com os nomes usados em `sap_rpa/rotinas.py`.

Cada script recebe o caminho do CSV como primeiro argumento
(`WScript.Arguments(0)`), usa a sessão já aberta e deve terminar com
`WScript.Quit 1` em caso de erro.
