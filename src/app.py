import os
import httpx
import streamlit as st

API_URL = os.getenv("RAG_API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Consulta a NRs — RAG Compliance",
    page_icon="📘",
    layout="wide",
)

st.title("📘 Consulta a Normas Regulamentadoras (NRs)")
st.caption("Corpus fechado: NR-01, NR-06, NR-10, NR-17 (Anexos I e II) e NR-35")

with st.sidebar:
    st.header("Configurações")
    model_name = st.selectbox("Modelo LLM", options=["gemini", "groq"], index=0)
    if st.button("Limpar histórico"):
        st.session_state.messages = []
        st.session_state.last_sources = []
        st.session_state.last_abstained = False
        st.rerun()

    st.markdown("### Status da API")
    try:
        health = httpx.get(f"{API_URL}/health", timeout=5.0).json()
        st.success(f"Online | {health.get('indexed_chunks', 0)} chunks indexados")
    except Exception:
        st.warning(
            f"API offline em {API_URL}. Inicie com: `uvicorn src.api:app --reload`"
        )

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "ai",
            "content": "Olá! Faça uma pergunta sobre NR-01, NR-06, NR-10, NR-17 ou NR-35. "
            "Todas as respostas trazem citação e trecho original ao lado.",
        }
    ]
if "last_sources" not in st.session_state:
    st.session_state.last_sources = []
if "last_abstained" not in st.session_state:
    st.session_state.last_abstained = False

col_chat, col_fontes = st.columns([3, 2], gap="large")

with col_chat:
    for msg in st.session_state.messages:
        role_label = "assistant" if msg["role"] == "ai" else "user"
        with st.chat_message(role_label):
            st.markdown(msg["content"])

    if user_query := st.chat_input(
        "Pergunte sobre NR-01, NR-06, NR-10, NR-17 ou NR-35..."
    ):
        st.session_state.messages.append({"role": "human", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)

        with st.chat_message("assistant"):
            with st.spinner("Consultando normas..."):
                try:
                    resp = httpx.post(
                        f"{API_URL}/ask",
                        json={
                            "query": user_query,
                            "chat_history": st.session_state.messages[:-1],
                            "model_name": model_name,
                        },
                        timeout=60.0,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    answer = data["answer"]
                    st.session_state.last_sources = data["sources"]
                    st.session_state.last_abstained = data["abstained"]

                    if data["abstained"]:
                        st.warning(
                            "Abstenção acionada: base insuficiente nos documentos."
                        )
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "ai", "content": answer})
                except Exception as exc:
                    st.error(f"Erro ao consultar API: {exc}")

with col_fontes:
    st.subheader("📄 Trechos originais citados")
    if st.session_state.last_abstained and not st.session_state.last_sources:
        st.info("Nenhum trecho atingiu o threshold mínimo de relevância.")
    elif not st.session_state.last_sources:
        st.info("Faça uma pergunta para visualizar as fontes originais lado a lado.")
    else:
        for idx, src in enumerate(st.session_state.last_sources, start=1):
            titulo = (
                f"[{idx}] {src['citacao']} "
                f"(pág. {src['pagina_ini']}-{src['pagina_fim']})"
            )
            with st.expander(titulo, expanded=(idx <= 2)):
                st.caption(f"Arquivo: `{src['source']}` | Seção: {src['secao'] or '-'}")
                st.text(src["conteudo"])
