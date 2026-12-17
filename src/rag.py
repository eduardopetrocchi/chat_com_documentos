from functools import lru_cache
import shutil

from langchain_chroma import Chroma
from langchain_classic.chains import (
    create_history_aware_retriever,
    create_retrieval_chain,
)
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder,
    PromptTemplate,
)
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings

from src.chunker import ingerir
from src.config import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROQ_MODEL,
    EMBEDDING_MODEL,
    SCORE_THRESHOLD,
    TOP_K,
    VECTORSTORE_PATH,
)

ABSTENTION_FALLBACK = (
    "não encontrei base nos documentos — nenhum trecho das normas indexadas "
    "(NR-01, NR-06, NR-10, NR-17 e NR-35) atingiu relevância suficiente para responder à pergunta."
)


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},
    )


def get_vectorstore(reset: bool = False) -> Chroma:
    """Carrega o índice Chroma existente ou recria a partir de data/raw com ids únicos."""
    embeddings = get_embeddings()
    if reset and VECTORSTORE_PATH.exists():
        shutil.rmtree(VECTORSTORE_PATH)
        VECTORSTORE_PATH.mkdir(parents=True, exist_ok=True)

    chroma_db = VECTORSTORE_PATH / "chroma.sqlite3"
    if chroma_db.exists() and not reset:
        return Chroma(
            persist_directory=str(VECTORSTORE_PATH),
            embedding_function=embeddings,
        )

    chunks = ingerir()
    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        ids=[c.metadata["chunk_id"] for c in chunks],
        persist_directory=str(VECTORSTORE_PATH),
        collection_metadata={"hnsw:space": "cosine"},
    )


def build_llm(model_name: str = "gemini") -> ChatGroq | ChatGoogleGenerativeAI:
    """Cria o cliente do provedor de linguagem selecionado."""
    if model_name == "groq":
        return ChatGroq(model=DEFAULT_GROQ_MODEL, temperature=0.1, max_retries=2)
    if model_name == "gemini":
        return ChatGoogleGenerativeAI(model=DEFAULT_GEMINI_MODEL, temperature=0.1)
    raise ValueError(f"Modelo '{model_name}' não suportado. Use 'gemini' ou 'groq'.")


@lru_cache(maxsize=2)
def get_rag_chain(model_name: str = "gemini"):
    """Monta a cadeia RAG com recuperação consciente do histórico da conversa."""
    vectorstore = get_vectorstore(reset=False)
    retriever = vectorstore.as_retriever(
        search_type="similarity_score_threshold",
        search_kwargs={"score_threshold": SCORE_THRESHOLD, "k": TOP_K},
    )
    llm = build_llm(model_name)

    context_q_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Dado o histórico da conversa e a última pergunta do usuário, "
                "formule uma pergunta independente que possa ser entendida sem o histórico. "
                "NÃO responda à pergunta, apenas reformule-a se necessário; caso contrário, devolva como está.",
            ),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )
    history_aware_retriever = create_history_aware_retriever(
        llm=llm, retriever=retriever, prompt=context_q_prompt
    )

    document_prompt = PromptTemplate.from_template(
        "[Fonte: {citacao} | Págs.: {pagina_ini}-{pagina_fim}]\n{page_content}"
    )

    qa_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Você é um assistente especialista em Normas Regulamentadoras (NRs) do trabalho.\n"
                "Responda usando EXCLUSIVAMENTE os trechos do contexto abaixo.\n"
                "Regras obrigatórias:\n"
                "1. Antes de responder, verifique se o contexto trata DIRETAMENTE da norma e do assunto perguntados. "
                "Se o contexto apenas citar outra norma (ex.: NR-07, NR-12, NR-32) sem trazer a regra pedida, NÃO responda com base em suposições ou conhecimento prévio.\n"
                "2. Se o contexto estiver vazio ou não contiver evidência para responder à pergunta, "
                'responda exatamente iniciando com: "não encontrei base nos documentos" e liste objetivamente o que faltou.\n'
                "3. Se o contexto responder apenas parcialmente, responda o que está comprovado nos trechos e indique explicitamente o que não foi encontrado.\n"
                "4. Toda afirmação feita deve citar explicitamente a fonte no formato (NR-XX, item/seção, pág. Y).\n"
                "5. Não invente informações nem extrapole além do texto fornecido.\n\n"
                "Contexto:\n{context}",
            ),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )

    qa_chain = create_stuff_documents_chain(
        llm=llm, prompt=qa_prompt, document_prompt=document_prompt
    )
    return create_retrieval_chain(history_aware_retriever, qa_chain)


def _to_lc_history(history: list[dict[str, str]] | None) -> list[BaseMessage]:
    msgs: list[BaseMessage] = []
    for item in history or []:
        role = item.get("role", "")
        content = item.get("content", "")
        if role == "human":
            msgs.append(HumanMessage(content=content))
        elif role == "ai":
            msgs.append(AIMessage(content=content))
    return msgs


def ask_rag(
    query: str,
    chat_history: list[dict[str, str]] | None = None,
    model_name: str = "gemini",
) -> dict:
    """Executa consulta RAG com abstenção determinística e retorna resposta + fontes."""
    rag_chain = get_rag_chain(model_name)
    result = rag_chain.invoke(
        {"input": query, "chat_history": _to_lc_history(chat_history)}
    )

    docs = result.get("context", [])
    answer = ABSTENTION_FALLBACK if not docs else result["answer"]
    abstained = "não encontrei base nos documentos" in answer.lower()

    sources = [
        {
            "citacao": d.metadata.get("citacao", ""),
            "norma": d.metadata.get("norma", ""),
            "secao": d.metadata.get("secao", ""),
            "source": d.metadata.get("source", ""),
            "pagina_ini": d.metadata.get("pagina_ini", 0),
            "pagina_fim": d.metadata.get("pagina_fim", 0),
            "conteudo": d.page_content,
        }
        for d in docs
    ]

    return {
        "answer": answer,
        "abstained": abstained,
        "sources": sources,
    }
