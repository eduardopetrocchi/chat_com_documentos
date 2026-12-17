# Chat Regulatório sobre Normas Regulamentadoras (NRs)

Assistente RAG para consulta técnica e de *compliance* sobre um corpus fechado de Normas Regulamentadoras do MTE (**NR-01**, **NR-06**, **NR-10**, **NR-17 + Anexos I e II** e **NR-35**), com **chunking estrutural**, solicitação de **citações** (norma, item/seção e página) e trechos de origem exibidos ao lado da resposta, além de abstenção orientada por relevância e grounding.

> **Requisitos:** Python 3.10 ou superior. As chaves de API devem ser configuradas localmente no arquivo `.env`; nunca publique esse arquivo.

---

## Sobre esta experiência: descobrindo o Chunking Estrutural

Esta foi a **minha primeira experiência usando chunking estrutural** — até então eu só conhecia a abordagem tradicional de fatiamento por tamanho fixo (`RecursiveCharacterTextSplitter`), que costuma cortar artigos, alíneas e tabelas ao meio.

Descobrir e construir um *chunker* estrutural do zero para normas técnicas brasileiras foi muito interessante: em vez de quebrar texto às cegas a cada N caracteres, o parser lê a hierarquia real das NRs (capítulos, itens decimais como `10.15.4`, alíneas, anexos e glossários) e preserva metadados exatos de `norma`, `secao`, `item_ini`/`item_fim`, `pagina_ini`/`pagina_fim` e `citacao`. O resultado mudou completamente a qualidade da recuperação e tornou possível exibir a fonte exata lado a lado com a resposta.

---

## Principais diferenciais

- **Corpus fechado e estruturado:** 7 PDFs oficiais (377 chunks estruturais).
- **Chunking estrutural (`src/chunker.py`):** agrupamento por item/subitem, seção, anexo e glossário, sem cortes cegos.
- **Citações e trechos de origem:** o prompt solicita citações no formato `(NR-XX, item/seção, pág. Y)`; a interface Streamlit exibe os trechos recuperados ao lado do chat para conferência.
- **Abstenção em duas camadas:**
  1. Filtro vetorial por *threshold* de similaridade (`score_threshold=0.57`, `k=8` no Chroma com `BAAI/bge-m3`).
  2. Instruções de *grounding* no prompt para evitar respostas sem evidência suficiente, inclusive sobre normas vizinhas não indexadas (ex.: NR-07, NR-12, NR-32).

> **Limitação:** as respostas são geradas por um modelo de linguagem e podem conter erros. Confira as fontes citadas nos documentos originais; o sistema não substitui análise técnica ou jurídica.

---

## Estrutura do projeto

```text
01-chat-documento/
├── configs/normas.yaml      # Lista de NRs e hiperparâmetros (threshold, k, embedding)
├── data/raw/                # PDFs oficiais das NRs
├── docs/metrics.md          # Detalhamento da avaliação (60 perguntas)
├── notebooks/notebook.ipynb # Prototipação completa das Fases 1 a 4
├── src/
│   ├── config.py            # Carregamento de configs e variáveis de ambiente
│   ├── chunker.py           # Parser e chunker estrutural de NRs
│   ├── rag.py               # Chroma (upsert por chunk_id), retriever e chain RAG
│   ├── schemas.py           # Contratos Pydantic da API
│   ├── api.py               # Backend FastAPI (/health, /ingest, /ask)
│   └── app.py               # Interface Streamlit (chat + painel de citações)
├── tests/                   # Testes automatizados (chunker, RAG e API)
├── projeto.md               # Contexto e roadmap do projeto
├── .env.example
├── .gitattributes
├── .gitignore
├── LICENSE                  # Licença MIT para o código do projeto
└── requirements.txt
```

---

## Resultados obtidos (Suíte de 60 perguntas)

| Métrica | Resultado | Meta |
|---|---|---|
| **Abstenção fora do escopo** | **100,0% (30/30)** | > 90% |
| **Respostas dentro do escopo** | **93,3% (28/30)** | — |
| **Respostas com fonte esperada + citação** | **93,3% (28/30)** | — |

Mais detalhes sobre a calibração do *threshold* e as lições aprendidas estão em [docs/metrics.md](docs/metrics.md).
Os resultados representam a avaliação descrita em `docs/metrics.md`, não uma garantia de desempenho para toda pergunta.

---

## Como executar

1. **Instalar dependências e configurar chaves:**
   ```bash
   pip install -r requirements.txt
   cp .env.example .env
   # Preencha GEMINI_API_KEY e/ou GROQ_API_KEY no .env
   ```

2. **Subir a API FastAPI:**
   ```bash
   uvicorn src.api:app --reload --port 8000
   ```

3. **Subir a interface Streamlit** (em outro terminal):
   ```bash
   streamlit run src/app.py
   ```

4. **Executar os testes:**
   ```bash
   pytest -v
   ```

   Os testes de integração em `tests/test_api.py` e `tests/test_rag.py` consultam o modelo Gemini e precisam de `GEMINI_API_KEY`, conexão com a internet e dos PDFs em `data/raw/`. O teste do chunker não requer uma chave de provedor.

## Licença e documentos de origem

O código do projeto está sob a licença [MIT](LICENSE). Os PDFs em `data/raw/` são documentos de terceiros e não são relicenciados por essa licença; confirme as condições de redistribuição junto às fontes oficiais antes de republicá-los.
