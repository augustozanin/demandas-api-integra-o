#!/usr/bin/env python3
"""
Script de administração — cria um novo cliente da API.

Uso:
    python scripts/create_client.py

O script solicitará o nome e o client_id desejado,
gerará um client_secret aleatório e salvará no banco.
"""
import sys
import os
import secrets
import sqlite3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import bcrypt
from app.core.config import settings




def main():
    print("=== Criar novo cliente da API ===\n")

    nome = input("Nome do cliente (ex: Sistema ERP): ").strip()
    if not nome:
        print("Erro: nome não pode ser vazio.")
        sys.exit(1)

    client_id = input("client_id (ex: erp-producao): ").strip()
    if not client_id:
        print("Erro: client_id não pode ser vazio.")
        sys.exit(1)

    client_secret = secrets.token_urlsafe(32)
    salt = bcrypt.gensalt()
    secret_hash = bcrypt.hashpw(client_secret.encode(), salt).decode()

    conn = sqlite3.connect(settings.database_url)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS clientes_api (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id   TEXT NOT NULL UNIQUE,
            secret_hash TEXT NOT NULL,
            nome        TEXT NOT NULL,
            ativo       INTEGER NOT NULL DEFAULT 1,
            criado_em   TEXT DEFAULT (strftime('%d/%m/%Y %H:%M', 'now', 'localtime'))
        )
    """)

    try:
        conn.execute(
            "INSERT INTO clientes_api (client_id, secret_hash, nome) VALUES (?, ?, ?)",
            (client_id, secret_hash, nome),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        print(f"\nErro: client_id '{client_id}' já existe no banco.")
        conn.close()
        sys.exit(1)

    conn.close()

    print("\n✅ Cliente criado com sucesso! Guarde as credenciais abaixo com segurança:")
    print("-" * 52)
    print(f"  Nome         : {nome}")
    print(f"  client_id    : {client_id}")
    print(f"  client_secret: {client_secret}")
    print("-" * 52)
    print("⚠️  O client_secret NAO pode ser recuperado depois. Anote agora!\n")


if __name__ == "__main__":
    main()
