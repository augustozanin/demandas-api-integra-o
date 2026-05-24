from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from datetime import timedelta

import aiosqlite

from app.core.database import get_db
from app.core.security import verify_secret, create_access_token
from app.core.config import settings

router = APIRouter()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_days: int


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Obter token de acesso",
    description=(
        "Autentica um cliente da API usando `client_id` e `client_secret`. "
        "Retorna um JWT Bearer válido por **{} dias**. "
        "Use o token no header `Authorization: Bearer <token>` em todas as requisições."
    ).format(settings.jwt_expiration_days),
)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Use os campos:
    - **username** → client_id
    - **password** → client_secret
    """
    async with db.execute(
        "SELECT id, client_id, secret_hash, nome, ativo FROM clientes_api WHERE client_id = ?",
        (form.username,),
    ) as cursor:
        row = await cursor.fetchone()

    if not row or not verify_secret(form.password, row["secret_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="client_id ou client_secret inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not row["ativo"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cliente desativado. Entre em contato com o administrador.",
        )

    token = create_access_token(
        data={"sub": row["client_id"], "nome": row["nome"]},
        expires_delta=timedelta(days=settings.jwt_expiration_days),
    )

    return TokenResponse(
        access_token=token,
        expires_in_days=settings.jwt_expiration_days,
    )
