from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
import aiosqlite
from datetime import datetime

from app.core.database import get_db
from app.schemas.schemas import ComentarioResponse, ComentarioCreate, ComentarioCreateAPI, MessageResponse

router = APIRouter()


# ──────────────────────────────────────────
# GET /demandas/{id}/comentarios
# ──────────────────────────────────────────

@router.get(
    "/{demanda_id}/comentarios",
    response_model=List[ComentarioResponse],
    summary="Listar comentários de uma demanda",
    description="""
Retorna todos os comentários vinculados a uma demanda, ordenados do mais antigo para o mais recente.

O `id` da demanda vai na URL:
```
GET /demandas/1/comentarios
GET /demandas/42/comentarios
```

### 📦 Estrutura da resposta

```json
[
  {
    "id": 1,
    "demanda_id": 1,
    "comentario": "Verificado, corrigindo agora.",
    "autor": "João Silva",
    "data": "02/05/2025 10:00"
  }
]
```

Retorna uma lista vazia `[]` se a demanda não tiver comentários.
Retorna `404` se a demanda não existir.
""",
)
async def listar_comentarios(
    demanda_id: int,
    db: aiosqlite.Connection = Depends(get_db),
):
    # Valida se a demanda existe
    async with db.execute("SELECT id FROM demandas WHERE id = ?", (demanda_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Demanda com id={demanda_id} não encontrada.",
            )

    async with db.execute(
        """SELECT id, demanda_id, comentario, autor, data
           FROM comentarios
           WHERE demanda_id = ?
           ORDER BY id ASC""",
        (demanda_id,),
    ) as cur:
        rows = await cur.fetchall()

    return [ComentarioResponse(**dict(r)) for r in rows]


# ──────────────────────────────────────────
# POST /demandas/{id}/comentarios
# ──────────────────────────────────────────

@router.post(
    "/{demanda_id}/comentarios",
    response_model=ComentarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Adicionar comentário a uma demanda",
    description="""
Adiciona um novo comentário a uma demanda existente.

O autor é identificado pelo **e-mail** — deve estar cadastrado no sistema.
O campo `autor` é preenchido automaticamente com o nome do usuário encontrado.

O `id` da demanda vai na URL:
```
POST /demandas/1/comentarios
POST /demandas/42/comentarios
```

### 📋 Body (JSON)

```json
{
  "email_autor": "joao.silva@empresa.com",
  "comentario": "Já verifiquei o problema, corrigindo até amanhã."
}
```

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `email_autor` | string | ✅ | E-mail do autor. Deve existir na base de usuários |
| `comentario` | string | ✅ | Texto do comentário |

### 📦 Retorno

```json
{
  "id": 5,
  "demanda_id": 1,
  "comentario": "Já verifiquei o problema, corrigindo até amanhã.",
  "autor": "João Silva",
  "data": "24/05/2025 14:30"
}
```

Retorna `404` se a demanda não existir.
Retorna `422` se o e-mail do autor não estiver cadastrado.
""",
)
async def adicionar_comentario(
    demanda_id: int,
    body: "ComentarioCreateAPI",
    db: aiosqlite.Connection = Depends(get_db),
):
    # Valida se a demanda existe
    async with db.execute("SELECT id FROM demandas WHERE id = ?", (demanda_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Demanda com id={demanda_id} não encontrada.",
            )

    # Valida se o autor existe pelo email
    async with db.execute(
        "SELECT nome FROM usuarios WHERE email = ?", (body.email_autor,)
    ) as cur:
        usuario = await cur.fetchone()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Usuário com email '{body.email_autor}' não encontrado. O autor deve estar cadastrado no sistema.",
        )

    nome_autor = usuario["nome"]
    data = datetime.now().strftime("%d/%m/%Y %H:%M")

    async with db.execute(
        "INSERT INTO comentarios (demanda_id, comentario, autor, data) VALUES (?, ?, ?, ?)",
        (demanda_id, body.comentario, nome_autor, data),
    ) as cur:
        novo_id = cur.lastrowid

    await db.commit()

    return ComentarioResponse(
        id=novo_id,
        demanda_id=demanda_id,
        comentario=body.comentario,
        autor=nome_autor,
        data=data,
    )