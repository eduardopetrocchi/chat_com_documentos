# Métricas e Calibração — Fase 3

## 1. Corpus indexado

- **Total de documentos:** 7 PDFs oficiais em `data/raw/`
- **Total de chunks estruturais:** `377` (indexados no Chroma com `BAAI/bge-m3`, `normalize_embeddings=True`, distância cosseno e *upsert* por `chunk_id` para evitar duplicações)

| Norma | Chunks | Média de caracteres |
|---|---:|---:|
| NR-01 | 38 | 1.349 |
| NR-06 | 37 | 690 |
| NR-10 | 119 | 715 |
| NR-17 | 70 | 811 |
| NR-17 (Anexo I) | 16 | 660 |
| NR-17 (Anexo II) | 29 | 936 |
| NR-35 | 68 | 746 |

---

## 2. Calibração do `score_threshold` (60 perguntas)

Avaliação com **30 perguntas dentro do escopo** e **30 perguntas fora do escopo** (outras NRs como NR-05/07/12/15/32, CLT, LGPD, Lei de Licitações e temas gerais):

- **Dentro do escopo:** `min=0.5788` | `média=0.7014` | `max=0.8253`
- **Fora do escopo:** `min=0.2680` | `média=0.4591` | `max=0.6229`

| Configuração | Dentro do escopo (fonte + citação) | Fora do escopo (abstenção) |
|---|---:|---:|
| `score_threshold=0.59`, `k=4` | `25/30 (83,3%)` | `30/30 (100,0%)` *(29 retriever + 1 grounding)* |
| **`score_threshold=0.57`, `k=8` + grounding refinado** | **`28/30 (93,3%)`** | **`30/30 (100,0%)`** *(26 retriever + 4 grounding)* |

---

## 3. Lições aprendidas durante o projeto

1. **Idempotência no Chroma (`ids=`):** reexecutar a indexação sem `ids` duplicava os chunks no mesmo `persist_directory`, empurrando itens relevantes (como o `10.15.4` da NR-10) para fora da janela `k=8`. Passar `ids=[c.metadata["chunk_id"] for c in chunks]` resolveu o problema.
2. **Curto-circuito antes do LLM:** quando o *retriever* retorna lista vazia, o código responde diretamente com a mensagem padrão de abstenção, economizando tokens e evitando chamadas desnecessárias à API.
3. **Limites de TPM em avaliação em lote:** o modelo `openai/gpt-oss-120b` no Groq (*on_demand*) possui limite de 8.000 TPM; para rodar suítes de 60 perguntas em lote, o `gemini-2.5-flash` mostrou-se mais estável.
