from src.rag import ask_rag, get_vectorstore


def test_vectorstore_has_no_duplicates():
    vs = get_vectorstore(reset=False)
    assert vs._collection.count() == 377


def test_ask_rag_nr10_pie_retrieves_10_15_4():
    res = ask_rag(
        "Quais documentos devem compor o prontuário de instalações elétricas na NR-10?",
        model_name="gemini",
    )
    assert res["abstained"] is False
    assert any(
        "10.15.4" in s["citacao"] or "10.15.4" in s["conteudo"] for s in res["sources"]
    )
