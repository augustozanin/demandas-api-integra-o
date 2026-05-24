from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.security import get_current_client
from app.routers import demandas, prioridades, comentarios, usuarios, auth

# ──────────────────────────────────────────
# Instância principal
# ──────────────────────────────────────────

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
API de integração para o sistema de demandas.

## Autenticação

Esta API utiliza **JWT Bearer Token** (OAuth2 Client Credentials).

**Fluxo:**
1. Solicite suas credenciais ao administrador (`client_id` + `client_secret`)
2. Faça um `POST /auth/token` com as credenciais para obter um token
3. Use o token no header `Authorization: Bearer <token>` em todas as requisições
4. O token expira em **30 dias** — renove fazendo uma nova requisição ao `/auth/token`
""",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    swagger_ui_parameters={"defaultModelsExpandDepth": 1, "persistAuthorization": True},
)

# ──────────────────────────────────────────
# CORS
# ──────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────
# Routers
# ──────────────────────────────────────────

# Autenticação — público (sem JWT)
app.include_router(auth.router, prefix="/auth", tags=["Autenticação"])

# Endpoints de negócio — protegidos por JWT
jwt_dep = [Depends(get_current_client)]

app.include_router(
    demandas.router, prefix="/demandas", tags=["Demandas"], dependencies=jwt_dep
)
app.include_router(
    prioridades.router, prefix="/prioridades", tags=["Prioridades"], dependencies=jwt_dep
)
app.include_router(
    comentarios.router, prefix="/demandas", tags=["Comentários"], dependencies=jwt_dep
)
app.include_router(
    usuarios.router, prefix="/usuarios", tags=["Usuários"], dependencies=jwt_dep
)

# ──────────────────────────────────────────
# Health check — público
# ──────────────────────────────────────────

@app.get("/health", tags=["Status"], summary="Health check da API")
async def health():
    return {"status": "ok", "version": settings.app_version}
