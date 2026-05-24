from pydantic import BaseModel, Field
from typing import Optional, List


# ──────────────────────────────────────────
# Prioridades
# ──────────────────────────────────────────

class PrioridadeBase(BaseModel):
    peso: int = Field(..., ge=1, description="Peso numérico da prioridade")
    valor: str = Field(..., description="Descrição da prioridade (ex: Baixa, Média, Alta)")


class PrioridadeCreate(PrioridadeBase):
    pass


class PrioridadeResponse(PrioridadeBase):
    id: int

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────
# Demandas
# ──────────────────────────────────────────

class DemandaBase(BaseModel):
    titulo: str = Field(..., description="Título da demanda")
    descricao: str = Field(..., description="Descrição detalhada")
    prazo: Optional[str] = Field(None, description="Prazo (formato YYYY-MM-DD)")
    id_prioridade: int = Field(..., description="ID da prioridade")


class DemandaCreate(DemandaBase):
    email_solicitante: str = Field(..., description="E-mail do solicitante. Deve estar cadastrado no sistema.")


class DemandaUpdate(BaseModel):
    titulo: Optional[str] = None
    descricao: Optional[str] = None
    solicitante: Optional[str] = None
    prazo: Optional[str] = None
    status: Optional[str] = Field(
        None,
        description="Status da demanda",
        examples=["Aberta", "Em andamento", "Concluída", "Cancelada"]
    )
    id_prioridade: Optional[int] = None


class DemandaResponse(BaseModel):
    id: int
    titulo: str
    descricao: str
    solicitante: str
    data_criacao: str
    prazo: Optional[str]
    status: str
    id_prioridade: int
    prioridade_nome: Optional[str] = Field(None, description="Descrição da prioridade (ex: Alta)")
    prioridade_peso: Optional[int] = Field(None, description="Peso numérico da prioridade")

    model_config = {"from_attributes": True}


class DemandaDetalheResponse(DemandaResponse):
    """Demanda completa, incluindo lista de comentários."""
    comentarios: List["ComentarioResponse"] = []


class DemandaListResponse(BaseModel):
    """Envelope de paginação para listagem de demandas."""
    total: int = Field(..., description="Total de registros sem paginação")
    limit: int
    offset: int
    items: List[DemandaResponse]


# ──────────────────────────────────────────
# Comentários
# ──────────────────────────────────────────

class ComentarioBase(BaseModel):
    comentario: str = Field(..., description="Texto do comentário")
    autor: str = Field(..., description="Nome do autor do comentário")


class ComentarioCreate(ComentarioBase):
    pass


class ComentarioCreateAPI(BaseModel):
    email_autor: str = Field(..., description="E-mail do autor. Deve estar cadastrado no sistema.")
    comentario: str = Field(..., description="Texto do comentário.")


class ComentarioResponse(ComentarioBase):
    id: int
    demanda_id: int
    data: str

    model_config = {"from_attributes": True}


# Resolve forward reference
DemandaDetalheResponse.model_rebuild()


# ──────────────────────────────────────────
# Usuários
# ──────────────────────────────────────────

class UsuarioBase(BaseModel):
    nome: str = Field(..., description="Nome completo")
    email: str = Field(..., description="E-mail único do usuário")


class UsuarioCreate(UsuarioBase):
    senha: str = Field(..., min_length=6, description="Senha (mínimo 6 caracteres)")


class UsuarioResponse(UsuarioBase):
    id: int
    criado_em: str

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────
# Resposta genérica
# ──────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str