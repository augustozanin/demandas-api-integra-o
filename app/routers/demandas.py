from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
import aiosqlite

from app.core.database import get_db
from app.schemas.schemas import DemandaListResponse, DemandaDetalheResponse, DemandaResponse, DemandaCreate, ComentarioResponse, MessageResponse

router = APIRouter()

_SELECT_DEMANDAS = """
    SELECT
        d.id,
        d.titulo,
        d.descricao,
        d.solicitante,
        d.data_criacao,
        d.prazo,
        d.status,
        d.id_prioridade,
        p.valor  AS prioridade_nome,
        p.peso   AS prioridade_peso
    FROM demandas d
    LEFT JOIN prioridades p ON d.id_prioridade = p.id
"""


def _row_to_demanda(row: aiosqlite.Row) -> DemandaResponse:
    return DemandaResponse(**dict(row))


# ──────────────────────────────────────────
# GET /demandas
# ──────────────────────────────────────────

@router.get(
    "/",
    response_model=DemandaListResponse,
    summary="Listar demandas",
    description="""
Retorna a lista paginada de demandas, ordenadas por **prioridade (maior primeiro)**
e depois por **data de criação (mais antiga primeiro)**.

---

### 🔐 Autenticação

Todas as requisições precisam do token JWT no header:

```
Authorization: Bearer <seu_token>
```

Para obter o token, faça primeiro um `POST /auth/token` com seu `client_id` e `client_secret`.

---

### 📋 Como usar os filtros

Os parâmetros são enviados **na própria URL**, não no body. Exemplos:

**Todas as demandas (sem filtro):**
```
GET /demandas/
```

**Filtrar por status:**
```
GET /demandas/?status=Aberta
GET /demandas/?status=Concluída
```

**Filtrar por prioridade:**
```
GET /demandas/?prioridade=Alta
GET /demandas/?prioridade=Média
GET /demandas/?prioridade=Baixa
```

**Buscar por nome do solicitante (parcial):**
```
GET /demandas/?solicitante=João
```

**Buscar por texto no título:**
```
GET /demandas/?q=sistema
```

**Combinando filtros:**
```
GET /demandas/?status=Aberta&prioridade=Alta
GET /demandas/?status=Aberta&solicitante=João&prioridade=Alta
```

**Com paginação** (`limit` = quantos retornar, `offset` = a partir de qual):
```
GET /demandas/?limit=10&offset=0   ← primeira página
GET /demandas/?limit=10&offset=10  ← segunda página
GET /demandas/?limit=10&offset=20  ← terceira página
```

**Tudo junto:**
```
GET /demandas/?status=Aberta&prioridade=Alta&limit=5&offset=0
```

---

### 📦 Estrutura da resposta

```json
{
  "total": 42,
  "limit": 10,
  "offset": 0,
  "items": [
    {
      "id": 1,
      "titulo": "Corrigir relatório",
      "status": "Aberta",
      "prioridade_nome": "Alta",
      ...
    }
  ]
}
```

O campo `total` indica o total de registros encontrados (ignorando a paginação),
útil para calcular quantas páginas existem.
""",
)
async def listar_demandas(
    status: Optional[str] = Query(None, description="Status exato. Valores possíveis: `Aberta`, `Em andamento`, `Concluída`, `Cancelada`"),
    solicitante: Optional[str] = Query(None, description="Busca parcial pelo nome do solicitante (case-insensitive). Ex: `João` retorna `João Silva`, `João Pedro`, etc."),
    prioridade: Optional[str] = Query(None, description="Nome exato da prioridade. Valores possíveis: `Alta`, `Média`, `Baixa`"),
    q: Optional[str] = Query(None, description="Busca parcial no título da demanda"),
    limit: int = Query(10, ge=1, le=100, description="Quantidade de registros a retornar. Padrão: `10`. Máximo: `100`"),
    offset: int = Query(0, ge=0, description="Quantidade de registros a pular (para paginação). Padrão: `0`"),
    db: aiosqlite.Connection = Depends(get_db),
):
    where_clauses = []
    params = []

    if status:
        where_clauses.append("d.status = ?")
        params.append(status)

    if solicitante:
        where_clauses.append("d.solicitante LIKE ?")
        params.append(f"%{solicitante}%")

    if prioridade:
        where_clauses.append("p.valor = ?")
        params.append(prioridade)

    if q:
        where_clauses.append("d.titulo LIKE ?")
        params.append(f"%{q}%")

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    count_sql = f"SELECT COUNT(*) FROM demandas d LEFT JOIN prioridades p ON d.id_prioridade = p.id {where_sql}"
    async with db.execute(count_sql, params) as cur:
        total = (await cur.fetchone())[0]

    list_sql = f"""
        {_SELECT_DEMANDAS}
        {where_sql}
        ORDER BY p.peso DESC, d.data_criacao ASC
        LIMIT ? OFFSET ?
    """
    async with db.execute(list_sql, params + [limit, offset]) as cur:
        rows = await cur.fetchall()

    return DemandaListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[_row_to_demanda(r) for r in rows],
    )


# ──────────────────────────────────────────
# GET /demandas/{id}
# ──────────────────────────────────────────

@router.get(
    "/{demanda_id}",
    response_model=DemandaDetalheResponse,
    summary="Buscar demanda por ID",
    description="""
Retorna os dados completos de uma demanda pelo seu `id`, incluindo a lista de **comentários**.

O `id` vai na própria URL:
```
GET /demandas/1
GET /demandas/42
```

Caso o `id` não exista, a API retorna `404 Not Found`.

### 📦 Estrutura da resposta

```json
{
  "id": 1,
  "titulo": "Corrigir relatório",
  "descricao": "O relatório mensal está com erro...",
  "solicitante": "João Silva",
  "data_criacao": "01/05/2025 09:30",
  "prazo": "2025-05-31",
  "status": "Aberta",
  "id_prioridade": 3,
  "prioridade_nome": "Alta",
  "prioridade_peso": 3,
  "comentarios": [
    {
      "id": 1,
      "demanda_id": 1,
      "comentario": "Verificado, corrigindo agora.",
      "autor": "Maria",
      "data": "02/05/2025 10:00"
    }
  ]
}
```
""",
)
async def buscar_demanda(
    demanda_id: int,
    db: aiosqlite.Connection = Depends(get_db),
):
    async with db.execute(
        f"{_SELECT_DEMANDAS} WHERE d.id = ?", (demanda_id,)
    ) as cur:
        row = await cur.fetchone()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Demanda com id={demanda_id} não encontrada.",
        )

    async with db.execute(
        "SELECT id, demanda_id, comentario, autor, data FROM comentarios WHERE demanda_id = ?",
        (demanda_id,),
    ) as cur:
        comentarios_rows = await cur.fetchall()

    return DemandaDetalheResponse(
        **dict(row),
        comentarios=[ComentarioResponse(**dict(c)) for c in comentarios_rows],
    )


# ──────────────────────────────────────────
# POST /demandas
# ──────────────────────────────────────────

@router.post(
    "/",
    response_model=DemandaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar nova demanda",
    description="""
Cria uma nova demanda. O `status` é definido automaticamente como `Aberta` e a
`data_criacao` é gerada no momento da requisição.

O solicitante é identificado pelo **e-mail** — ele deve estar cadastrado no sistema.
O campo `solicitante` na demanda é preenchido automaticamente com o nome do usuário encontrado.

### 📋 Body (JSON)

```json
{
  "titulo": "Corrigir relatório mensal",
  "descricao": "O relatório de maio está com os totais errados na aba resumo.",
  "email_solicitante": "joao.silva@empresa.com",
  "id_prioridade": 3,
  "prazo": "2025-06-30"
}
```

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `titulo` | string | ✅ | Título da demanda |
| `descricao` | string | ✅ | Descrição detalhada |
| `email_solicitante` | string | ✅ | E-mail do solicitante. Deve existir na base de usuários |
| `id_prioridade` | int | ✅ | `1` = Baixa, `2` = Média, `3` = Alta |
| `prazo` | string | ❌ | Data no formato `YYYY-MM-DD`. Se não informado, fica sem prazo |

### 📦 Retorno

Retorna a demanda criada com todos os campos preenchidos, incluindo `id`, `status` e `data_criacao`.
""",
)
async def criar_demanda(
    demanda: DemandaCreate,
    db: aiosqlite.Connection = Depends(get_db),
):
    # Valida se o solicitante existe pelo email
    async with db.execute(
        "SELECT nome FROM usuarios WHERE email = ?", (demanda.email_solicitante,)
    ) as cur:
        usuario = await cur.fetchone()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Usuário com email '{demanda.email_solicitante}' não encontrado. O solicitante deve estar cadastrado no sistema.",
        )

    nome_solicitante = usuario["nome"]

    # Valida se a prioridade existe
    async with db.execute(
        "SELECT id FROM prioridades WHERE id = ?", (demanda.id_prioridade,)
    ) as cur:
        if not await cur.fetchone():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Prioridade com id={demanda.id_prioridade} não existe. Use 1 (Baixa), 2 (Média) ou 3 (Alta).",
            )

    from datetime import datetime
    data_criacao = datetime.now().strftime("%d/%m/%Y %H:%M")

    async with db.execute(
        """INSERT INTO demandas (titulo, descricao, solicitante, data_criacao, id_prioridade, prazo, status)
           VALUES (?, ?, ?, ?, ?, ?, 'Aberta')""",
        (demanda.titulo, demanda.descricao, nome_solicitante, data_criacao, demanda.id_prioridade, demanda.prazo),
    ) as cur:
        novo_id = cur.lastrowid

    await db.commit()

    async with db.execute(
        f"{_SELECT_DEMANDAS} WHERE d.id = ?", (novo_id,)
    ) as cur:
        row = await cur.fetchone()

    return _row_to_demanda(row)


# ──────────────────────────────────────────
# DELETE /demandas/{id}
# ──────────────────────────────────────────

@router.delete(
    "/{demanda_id}",
    response_model=MessageResponse,
    summary="Deletar demanda",
    description="""
Remove uma demanda pelo seu `id`. A operação também remove todos os **comentários** vinculados.

O `id` vai na própria URL:
```
DELETE /demandas/1
DELETE /demandas/42
```

Caso o `id` não exista, a API retorna `404 Not Found`.

> ⚠️ **Atenção:** a operação é irreversível.
""",
)
async def deletar_demanda(
    demanda_id: int,
    db: aiosqlite.Connection = Depends(get_db),
):
    # Verifica se existe
    async with db.execute("SELECT id FROM demandas WHERE id = ?", (demanda_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Demanda com id={demanda_id} não encontrada.",
            )

    # Remove comentários vinculados primeiro (integridade referencial)
    await db.execute("DELETE FROM comentarios WHERE demanda_id = ?", (demanda_id,))
    await db.execute("DELETE FROM demandas WHERE id = ?", (demanda_id,))
    await db.commit()

    return MessageResponse(message=f"Demanda id={demanda_id} removida com sucesso.")