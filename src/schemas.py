from typing import Literal
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["human", "ai"]
    content: str


class AskRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Pergunta sobre as NRs.")
    chat_history: list[ChatMessage] = Field(default_factory=list)
    model_name: Literal["gemini", "groq"] = "gemini"


class SourceItem(BaseModel):
    citacao: str
    norma: str
    secao: str
    source: str
    pagina_ini: int
    pagina_fim: int
    conteudo: str


class AskResponse(BaseModel):
    answer: str
    abstained: bool
    sources: list[SourceItem]


class IngestRequest(BaseModel):
    reset: bool = Field(
        default=False,
        description="Se True, recria o vectorstore do zero a partir de data/raw.",
    )


class IngestResponse(BaseModel):
    status: str
    total_chunks: int


class HealthResponse(BaseModel):
    status: str
    indexed_chunks: int
