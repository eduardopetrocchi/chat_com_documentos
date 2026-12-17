from fastapi import FastAPI, HTTPException

from src.rag import ask_rag, get_rag_chain, get_vectorstore
from src.schemas import (
    AskRequest,
    AskResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
)

app = FastAPI(
    title="Chat Regulatório — NRs",
    description="API RAG com chunking estrutural, citação obrigatória e abstenção.",
    version="1.0.0",
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Verifica a API e informa quantos chunks estão indexados."""
    vs = get_vectorstore(reset=False)
    return HealthResponse(status="ok", indexed_chunks=vs._collection.count())


@app.post("/ingest", response_model=IngestResponse)
def ingest(payload: IngestRequest) -> IngestResponse:
    """Indexa os PDFs e opcionalmente recria o índice vetorial."""
    vs = get_vectorstore(reset=payload.reset)
    get_rag_chain.cache_clear()
    return IngestResponse(status="ok", total_chunks=vs._collection.count())


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    """Consulta as normas e retorna resposta, fontes e estado de abstenção."""
    try:
        result = ask_rag(
            query=payload.query,
            chat_history=[m.model_dump() for m in payload.chat_history],
            model_name=payload.model_name,
        )
        return AskResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
