from src.chunker import ingerir


def test_ingerir_count_and_unique_chunk_ids():
    chunks = ingerir()
    assert len(chunks) == 377
    ids = [c.metadata["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids))


def test_structural_metadata_and_nr10_10_15_4():
    chunks = ingerir()
    sample = chunks[0]
    for key in ("source", "norma", "citacao", "pagina_ini", "pagina_fim", "chunk_id"):
        assert key in sample.metadata

    nr10_10_15_4 = [
        c
        for c in chunks
        if c.metadata["norma"] == "NR-10" and "10.15.4" in c.page_content
    ]
    assert len(nr10_10_15_4) >= 1
    assert nr10_10_15_4[0].metadata["pagina_ini"] >= 15
