"""Uso: python criar_usuario.py LOGIN"""
import getpass
import os
import sys

from dotenv import load_dotenv

from sap_rpa.auditoria import Banco

if len(sys.argv) != 2:
    raise SystemExit(__doc__)
load_dotenv()
Banco(os.getenv("BANCO", "rpa.db")).criar_usuario(sys.argv[1], getpass.getpass("Senha: "))
print("Usuário criado.")
