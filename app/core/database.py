import aiosqlite
from app.core.config import settings

CREATE_CLIENTES_API = """
CREATE TABLE IF NOT EXISTS clientes_api (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   TEXT NOT NULL UNIQUE,
    secret_hash TEXT NOT NULL,
    nome        TEXT NOT NULL,
    ativo       INTEGER NOT NULL DEFAULT 1,
    criado_em   TEXT DEFAULT (strftime('%d/%m/%Y %H:%M', 'now', 'localtime'))
);
"""


async def get_db() -> aiosqlite.Connection:
    """
    Dependency que fornece uma conexão com o banco de dados.
    Garante que a conexão seja fechada ao final de cada request.
    """
    async with aiosqlite.connect(settings.database_url) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON;")
        # Garante que a tabela de clientes existe (migração não-destrutiva)
        await db.execute(CREATE_CLIENTES_API)
        await db.commit()
        yield db
