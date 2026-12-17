import re
from dataclasses import dataclass
from pathlib import Path

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document

from src.config import DATA_RAW, NORMAS

RE_ANEXO = re.compile(
    r"^ANEXO\s+([IVX]+)\b(?:\s+da\s+NR\s*-?\s*\d+)?(?:\s*[-–:]\s*(\S.*))?\s*$"
)
RE_ITEM = re.compile(r"^(\d{1,2}(?:\.\d{1,3})+)\.?\s+([A-ZÀ-Ú“\"(].*)$")
RE_ITEM_LETRA = re.compile(r"^([A-Z]\.\d{1,2})\s+-\s+(\S.*)$")
RE_GRUPO_LETRA = re.compile(r"^([A-Z])\s+-\s+(\S.*)$")
RE_NUMPONTO = re.compile(r"^(\d{1,2})\.\s+(\S.*)$")
RE_SUBSEC = re.compile(r"^([A-Z])\.\s+([A-ZÀ-Ú][a-zà-ú]{2,20})\s*$")
RE_CAPTION = re.compile(r"^(Tabela|Quadro|Figura)\s+[\dIVX]+\s*-\s*\S")
RE_TERMO = re.compile(r"^([A-ZÀ-Ú][^:\n]{1,100}?)\s*(?::|\s[-–]\s)\s*(\S.*)$")
RE_ALINEA = re.compile(r"^[a-z]\)\s*\S")
RE_INCISO = re.compile(r"^[IVX]+\s+-\s")
RUIDO_TEXTO = re.compile(r"^Este texto não substitui o publicado no DOU\s*$")
NAO_TERMO = {"Exemplo", "Exemplos", "Observação", "Observações", "Nota", "Notas"}


@dataclass
class Atomo:
    """Unidade estrutural mínima extraída de uma Norma Regulamentadora."""

    num: str
    texto: str
    pag_ini: int
    pag_fim: int
    anexo: str | None = None
    anexo_titulo: str | None = None
    secao: str | None = None
    tipo: str = "item"
    termo: str | None = None
    n_linhas: int = 1


def _rot(anexo: str) -> str:
    return f"Anexo {anexo}" if re.fullmatch(r"[IVX]+", anexo) else anexo


def _prof(num: str) -> int:
    return num.count(".") + 1


def _linhas_pagina(texto: str) -> list[str]:
    linhas = [l.rstrip() for l in texto.splitlines() if not RUIDO_TEXTO.match(l)]
    for i, l in enumerate(linhas):
        if l.strip():
            if re.fullmatch(r"\s*\d{1,3}\s*", l):
                linhas[i] = ""
            break
    return linhas


def _eh_secao(titulo: str, estilo_lista: bool) -> tuple[bool, bool]:
    letras = [c for c in titulo if c.isalpha()]
    caps = bool(letras) and sum(c.isupper() for c in letras) / len(letras) >= 0.8
    if caps:
        return True, True
    curto = len(titulo) <= 120 and not titulo.rstrip().endswith((".", ":", ";", ","))
    return (curto and not estilo_lista), False


def extrair_atomos(paginas: list[Document], nr_num: str) -> list[Atomo]:
    """Extrai átomos estruturais (itens, termos de glossário e blocos de anexos)."""
    atomos: list[Atomo] = []
    atual: Atomo | None = None
    anexo = anexo_titulo = secao = sec_num = subsec = None
    glossario = estilo_lista = esperando_titulo = em_sumario = False
    vistos: set[str] = set()
    idx_sumario = n_livre = n_termo = 0

    def fechar():
        nonlocal atual
        if atual:
            atomos.append(atual)
            atual = None

    def rot_secao():
        return " > ".join(x for x in (secao, subsec) if x) or None

    def novo(num, texto, pag, tipo="item", termo=None):
        nonlocal atual
        fechar()
        atual = Atomo(
            num, texto, pag, pag, anexo, anexo_titulo, rot_secao(), tipo, termo
        )

    for doc in paginas:
        pag = doc.metadata.get("page", 0) + 1
        for linha in _linhas_pagina(doc.page_content):
            linha = linha.strip()
            if not linha:
                continue

            if m := RE_ANEXO.match(linha):
                if em_sumario:
                    continue
                fechar()
                anexo = m.group(1)
                anexo_titulo = m.group(2)
                secao = sec_num = subsec = None
                estilo_lista = False
                glossario = bool(anexo_titulo and "GLOSS" in anexo_titulo.upper())
                esperando_titulo = anexo_titulo is None
                continue
            if esperando_titulo:
                anexo_titulo = linha
                esperando_titulo = False
                glossario = "GLOSS" in linha.upper()
                continue
            if not em_sumario and linha.upper() in ("GLOSSÁRIO", "GLOSSARIO"):
                fechar()
                anexo = "Glossário"
                anexo_titulo = None
                secao = sec_num = subsec = None
                estilo_lista = False
                glossario = True
                continue
            if linha.upper() == "SUMÁRIO":
                if anexo is None:
                    fechar()
                    em_sumario = True
                    vistos = set()
                    idx_sumario = len(atomos)
                continue

            if anexo is not None:
                if RE_CAPTION.match(linha):
                    fechar()
                    secao = linha[:120]
                    sec_num = None
                    subsec = None
                    continue
                if m := RE_ITEM_LETRA.match(linha):
                    novo(m.group(1), f"{m.group(1)} {m.group(2)}", pag)
                    continue
                if (m := RE_GRUPO_LETRA.match(linha)) and m.group(2).isupper():
                    fechar()
                    secao = linha
                    sec_num = None
                    subsec = None
                    continue
                if sec_num is not None and RE_SUBSEC.match(linha):
                    fechar()
                    subsec = linha
                    continue
                if m := RE_NUMPONTO.match(linha):
                    n, titulo = m.groups()
                    eh_sec, caps = _eh_secao(titulo, estilo_lista)
                    if eh_sec:
                        fechar()
                        sec_num = n
                        secao = f"{n}. {titulo}"
                        subsec = None
                        estilo_lista = estilo_lista or caps
                        continue
                if (
                    not estilo_lista
                    and sec_num is not None
                    and (m := RE_ITEM.match(linha))
                    and m.group(1).split(".")[0] == sec_num
                ):
                    novo(m.group(1), f"{m.group(1)} {m.group(2)}", pag)
                    continue
                if glossario and (m := RE_TERMO.match(linha)):
                    termo = m.group(1).strip()
                    fim_frase = atual is None or atual.texto.rstrip().endswith(
                        (".", ":")
                    )
                    if (
                        fim_frase
                        and termo.split()[0] not in NAO_TERMO
                        and len(termo.split()) <= 14
                    ):
                        n_termo += 1
                        novo(f"termo-{n_termo}", linha, pag, "termo", termo)
                        continue

            elif (m := RE_ITEM.match(linha)) and m.group(1).split(".")[0] == nr_num:
                num = m.group(1)
                if em_sumario:
                    if num in vistos:
                        fechar()
                        del atomos[idx_sumario:]
                        em_sumario = False
                    else:
                        vistos.add(num)
                novo(num, f"{num} {m.group(2)}", pag)
                continue

            if atual and (
                atual.tipo != "livre" or len(atual.texto) + len(linha) <= 900
            ):
                quebra = (
                    atual.tipo == "livre"
                    or RE_ALINEA.match(linha)
                    or RE_INCISO.match(linha)
                    or RE_ITEM.match(linha)
                    or RE_NUMPONTO.match(linha)
                )
                atual.texto += ("\n" if quebra else " ") + linha
                atual.pag_fim = pag
                atual.n_linhas += 1
            elif anexo is not None:
                n_livre += 1
                novo(f"livre-{n_livre}", linha, pag, "livre")

    fechar()
    return atomos


def chunk_estrutural(
    paginas: list[Document],
    norma: str,
    source: str | None = None,
    min_chars: int = 400,
    max_chars: int = 1800,
) -> list[Document]:
    """Agrupa átomos respeitando hierarquia de capítulo/seção/anexo e gera metadados de citação."""
    nr_num = str(int(re.search(r"\d+", norma).group()))
    atomos = extrair_atomos(paginas, nr_num)

    chunks: list[Document] = []
    buf: list[Atomo] = []
    cap: str | None = None
    ctx_buf = None

    def grupo(a: Atomo) -> str:
        if a.tipo != "item":
            return a.tipo
        p = a.num.split(".")
        return ".".join(p[:2] if a.anexo else p[:3])

    def flush():
        nonlocal buf
        if not buf:
            return
        a0 = buf[0]
        a1 = buf[-1]
        anexo, sec = ctx_buf

        partes = [norma]
        if anexo:
            partes.append(
                _rot(anexo) + (f" - {a0.anexo_titulo}" if a0.anexo_titulo else "")
            )
        if sec:
            partes.append(sec)
        cabecalho = " | ".join(partes)

        nums: list[str] = []
        termos: list[str] = []

        if a0.tipo == "termo":
            termos = [a.termo for a in buf if a.termo]
            itens = (
                f"termo {termos[0]}"
                if len(termos) == 1
                else f"termos {termos[0]} a {termos[-1]}"
            )
        elif a0.tipo == "item":
            nums = [a.num for a in buf]
            itens = (
                f"item {nums[0]}" if len(nums) == 1 else f"itens {nums[0]} a {nums[-1]}"
            )
        else:
            itens = (
                f"p. {a0.pag_ini}"
                if a0.pag_ini == a1.pag_fim
                else f"pp. {a0.pag_ini}-{a1.pag_fim}"
            )

        citacao = ", ".join(
            p
            for p in (
                norma,
                _rot(anexo) if anexo else None,
                sec if anexo else None,
                itens,
            )
            if p
        )

        chunks.append(
            Document(
                page_content=cabecalho + "\n" + "\n".join(a.texto for a in buf),
                metadata={
                    "source": source or norma,
                    "norma": norma,
                    "anexo": anexo or "",
                    "secao": sec or "",
                    "tipo": a0.tipo,
                    "item_ini": nums[0] if nums else "",
                    "item_fim": nums[-1] if nums else "",
                    "itens": ", ".join(nums),
                    "termos": "; ".join(termos),
                    "pagina_ini": a0.pag_ini,
                    "pagina_fim": a1.pag_fim,
                    "citacao": citacao,
                    "chunk_id": f"{source or norma}:{len(chunks):04d}",
                },
            )
        )
        buf = []

    for i, a in enumerate(atomos):
        prox = atomos[i + 1] if i + 1 < len(atomos) else None

        if a.anexo is None and a.tipo == "item" and _prof(a.num) == 2:
            titulo = a.texto[len(a.num) + 1 :]
            if (
                prox
                and prox.anexo is None
                and prox.num.startswith(a.num + ".")
                and (titulo.isupper() or (a.n_linhas == 1 and len(a.texto) <= 110))
            ):
                flush()
                cap = a.texto
                continue

        ctx = (a.anexo, a.secao if a.anexo else cap)
        lim = max_chars if a.tipo == "item" else 900
        tam = sum(len(x.texto) for x in buf)

        if buf:
            mesmo = ctx == ctx_buf and a.tipo == buf[-1].tipo
            if not (
                mesmo
                and tam + len(a.texto) <= lim
                and (grupo(a) == grupo(buf[-1]) or tam < min_chars)
            ):
                flush()
        if not buf:
            ctx_buf = ctx
        buf.append(a)

    flush()
    return chunks


def ingerir(
    normas: list[tuple[str, str]] = NORMAS,
    raw_dir: Path = DATA_RAW,
) -> list[Document]:
    """Carrega os PDFs configurados e retorna todos os chunks estruturais."""
    todos: list[Document] = []
    for norma, arq in normas:
        paginas = PyMuPDFLoader(str(Path(raw_dir) / arq)).load()
        todos.extend(chunk_estrutural(paginas, norma, source=arq))
    return todos
