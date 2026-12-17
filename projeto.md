### 4. Chat que responde sobre um documento regulatório
*Derivado de: Chatbot com documentos*

**Cenário real:** qualquer área de compliance, jurídico ou operações precisa consultar norma técnica sem ler 200 páginas.

**O que construir**
- Corpus fechado e com estrutura clara: NRs, LGPD + guias da ANPD, ou um edital de licitação.
- Chunking **respeitando a estrutura** (artigo, inciso, seção), não por tamanho fixo.
- Resposta sempre com **citação do artigo/página** e trecho original exibido ao lado.
- **Abstenção obrigatória:** sem evidência suficiente, responde "não encontrei base nos documentos" e lista o que faltou.

**Stack:** Python, LangChain ou LlamaIndex, Chroma/pgvector, Streamlit, FastAPI.

**O que separa de um tutorial:** a abstenção. Recusar é mais difícil que responder, e é exatamente o comportamento que um sistema jurídico precisa ter.

**Números para mostrar:** taxa de abstenção em perguntas fora do escopo (meta: >90%), precisão das citações, % de respostas com fonte correta.

---

## 🗺️ Roadmap

1. **Fase 1 — Corpus e Ingestão Estruturada**
   - Escolher o corpus fechado (ex.: LGPD + guias ANPD, NRs ou edital de licitação).
   - Implementar extração de texto preservando metadados de página, artigo, inciso e seção (`pypdf` / `PyMuPDFLoader`).
   - Criar chunker estrutural (por artigo/seção, nunca por tamanho fixo cego) e indexar no FAISS ou `pgvector` com `BAAI/bge-m3`.

2. **Fase 2 — Pipeline RAG com Citação Obrigatória**
   - Construir a chain de recuperação com histórico (`create_history_aware_retriever` / LlamaIndex) retornando texto + metadados da fonte.
   - Estruturar o prompt e a saída para exigir citação explícita (artigo/página) e exibir o trecho original lado a lado.

3. **Fase 3 — Abstenção e Confiabilidade (Diferencial)**
   - Definir threshold de similaridade/relevância na recuperação e instrução estrita de grounding.
   - Implementar fluxo de abstenção obrigatória: sem evidência suficiente, responder `"não encontrei base nos documentos"` listando o que faltou.
   - Montar suíte de perguntas dentro e fora do escopo para medir taxa de abstenção (meta >90%) e precisão das citações.

4. **Fase 4 — API, Interface e Publicação**
   - Expor backend em **FastAPI** (endpoints de ingestão/consulta) e interface **Streamlit** exibindo resposta + painel lateral com trecho original citado.
   - Documentar métricas finais (% de abstenção fora do escopo, precisão das citações e % de respostas com fonte correta).

---

## 📚 Materiais de Estudo e Referências (Cursos)

- **Chatbots com documentos PDF:** conceitos de extração, embeddings, recuperação conversacional e interface Streamlit.
- **RAG com Chroma e LangChain:** indexação vetorial, embeddings Hugging Face e composição de chains.
- **RAG modular com LlamaIndex:** alternativa de arquitetura para recuperação e consulta de documentos.
- **Manipulação de PDFs com Python:** extração de texto e preservação de estrutura documental.
- **APIs com FastAPI e Pydantic:** organização de endpoints e contratos de dados.

Referências a materiais de estudo locais foram omitidas para manter este documento portável e evitar publicar caminhos específicos da máquina.


