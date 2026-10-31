from index import build_index
from llm import get_llm


def ask(question: str):
    index = build_index()

    query_engine = index.as_query_engine(llm=get_llm(), similarity_top_k=3)

    response = query_engine.query(question)

    print("\nAnswer:\n", response.response)
