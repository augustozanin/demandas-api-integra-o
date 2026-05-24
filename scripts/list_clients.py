#!/usr/bin/env python3
"""
Script de administração — lista os clientes da API.

Uso:
    python scripts/list_clients.py
"""
import sys
import os
import sqlite3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.core.config import settings


def main():
    conn = sqlite3.connect(settings.database_url)
    conn.row_factory = sqlite3.Row

    try:
        rows = conn.execute(
            "SELECT id, client_id, nome, ativo, criado_em FROM clientes_api ORDER BY id"
        ).fetchall()
    except sqlite3.OperationalError:
        print("Tabela clientes_api ainda não existe. Nenhum cliente cadastrado.")
        conn.close()
        return

    conn.close()

    if not rows:
        print("Nenhum cliente cadastrado.")
        return

    print(f"\n{'ID':<4} {'client_id':<25} {'Nome':<30} {'Ativo':<6} {'Criado em'}")
    print("-" * 80)
    for r in rows:
        status = "Sim" if r["ativo"] else "Não"
        print(f"{r['id']:<4} {r['client_id']:<25} {r['nome']:<30} {status:<6} {r['criado_em']}")
    print()


if __name__ == "__main__":
    main()
