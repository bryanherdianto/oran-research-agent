from fastmcp import FastMCP
import arxiv
from llama_index.core import Document


def fetch_arxiv_papers(query: str, max_results: int = 5):
    """
    Fetches papers from Arxiv and returns them as a list of LlamaIndex Document objects.
    This function can be used for both indexing and as a tool.
    """
    search = arxiv.Search(
        query=query, max_results=max_results, sort_by=arxiv.SortCriterion.Relevance
    )

    client = arxiv.Client()
    docs = []
    for result in client.results(search):
        docs.append(
            Document(
                text=f"Title: {result.title}\nSummary: {result.summary}",
                metadata={
                    "url": result.pdf_url,
                    "title": result.title,
                    "authors": [a.name for a in result.authors],
                },
            )
        )
    return docs


# Initialize FastMCP Server
mcp = FastMCP("Arxiv-Explorer")


@mcp.tool()
def search_arxiv(query: str, max_results: int = 5) -> str:
    """
    Searches Arxiv for research papers and returns titles and summaries.
    Use this when the user asks about academic topics or latest AI research.
    """
    docs = fetch_arxiv_papers(query, max_results)
    results = [f"{d.get_content()}\nURL: {d.metadata['url']}\n---" for d in docs]
    return "\n".join(results)


if __name__ == "__main__":
    mcp.run()
