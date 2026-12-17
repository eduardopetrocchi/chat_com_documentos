"""Carrega caminhos, normas e parâmetros usados pelo assistente RAG."""

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

# Resolva os caminhos a partir do projeto, independentemente do diretório atual.
ROOT_PATH = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_PATH.parent / ".env")
load_dotenv(ROOT_PATH / ".env")

# Diretórios usados para os documentos de origem e o índice vetorial.
DATA_RAW = ROOT_PATH / "data" / "raw"
VECTORSTORE_PATH = ROOT_PATH / "vectorstore"
VECTORSTORE_PATH.mkdir(parents=True, exist_ok=True)

# A configuração YAML é opcional; os valores padrão abaixo mantêm o app utilizável.
_CFG_PATH = ROOT_PATH / "configs" / "normas.yaml"
_CFG = (
    yaml.safe_load(_CFG_PATH.read_text(encoding="utf-8")) if _CFG_PATH.exists() else {}
)

# Normas disponíveis para ingestão, em formato (identificador, nome do arquivo).
NORMAS: list[tuple[str, str]] = [
    (item["norma"], item["arquivo"]) for item in _CFG.get("normas", [])
] or [
    ("NR-01", "nr-01-atualizada-2025-i-3.pdf"),
    ("NR-06", "nr-06-atualizada-2025-ii.pdf"),
    ("NR-10", "nr-10-atualizada-2026-1.pdf"),
    ("NR-17", "nr-17-atualizada-2023.pdf"),
    ("NR-17-I", "nr-17-anexo-i-checkout-atualizado-2023.pdf"),
    ("NR-17-II", "nr-17-anexo-ii-teleatendimento-atualizado-2023.pdf"),
    ("NR-35", "nr-35-atualizada-2025-1.pdf"),
]

# Parâmetros de recuperação e modelo de embeddings.
EMBEDDING_MODEL: str = _CFG.get("embedding_model", "BAAI/bge-m3")
SCORE_THRESHOLD: float = float(_CFG.get("score_threshold", 0.57))
TOP_K: int = int(_CFG.get("top_k", 8))

# Os nomes dos modelos de geração podem ser personalizados pelo ambiente.
DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
