#!/usr/bin/env python3
"""
Script de administração — ativa ou desativa um cliente da API.

Uso:
    python scripts/toggle_client.py
"""
import sys
import os
import sqlite3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.core.config import settings


def main():
    client_id = input("client_id para ativar/desativar: ").strip()

    conn = sqlite3.connect(settings.database_url)
    conn.row_factory = sqlite3.Row

    row = conn.execute(
        "SELECT id, nome, ativo FROM clientes_api WHERE client_id = ?", (client_id,)
    ).fetchone()

    if not row:
        print(f"Cliente '{client_id}' não encontrado.")
        conn.close()
        sys.exit(1)

    novo_status = 0 if row["ativo"] else 1
    conn.execute(
        "UPDATE clientes_api SET ativo = ? WHERE client_id = ?",
        (novo_status, client_id),
    )
    conn.commit()
    conn.close()

    label = "ATIVADO" if novo_status else "DESATIVADO"
    print(f"✅ Cliente '{row['nome']}' ({client_id}) foi {label}.")


if __name__ == "__main__":
    main()
