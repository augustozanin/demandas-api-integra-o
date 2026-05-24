# Demandas API

API de integração para o sistema de demandas, construída com **FastAPI**.

## Estrutura do projeto

```
demandas-api/
├── app/
│   ├── core/
│   │   ├── config.py       # Configurações via .env
│   │   ├── database.py     # Conexão com o SQLite (aiosqlite)
│   │   └── security.py     # Autenticação por API Key
│   ├── routers/
│   │   ├── demandas.py     # Endpoints de demandas
│   │   ├── prioridades.py  # Endpoints de prioridades
│   │   ├── comentarios.py  # Endpoints de comentários
│   │   └── usuarios.py     # Endpoints de usuários
│   ├── schemas/
│   │   └── schemas.py      # Modelos Pydantic (request/response)
│   └── main.py             # App FastAPI principal
├── .env.example
├── requirements.txt
└── run.py                  # Ponto de entrada
```

## Configuração

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Configurar variáveis de ambiente
cp .env.example .env
# Edite o .env e aponte DATABASE_URL para o arquivo demandas.db existente

# 3. Rodar o servidor
python run.py
```

## Documentação

- **Swagger UI** → http://localhost:8000/docs
- **ReDoc**       → http://localhost:8000/redoc
- **OpenAPI JSON**→ http://localhost:8000/openapi.json

## Autenticação

Todos os endpoints (exceto `/health`) exigem o header:

```
X-API-Key: <sua-api-key>
```

Configure `API_KEY` no `.env`. Se estiver vazio, a autenticação é desabilitada (modo dev).
