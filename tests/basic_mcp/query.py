from llama_index.core.tools import FunctionTool
from llama_index.core.agent.workflow import ReActAgent
from mcp_arxiv import fetch_arxiv_papers
from llm import get_llm


def get_agentic_researcher():
    llm = get_llm()

    # Wrap the function as usual
    arxiv_tool = FunctionTool.from_defaults(
        fn=fetch_arxiv_papers,
        name="arxiv_search",
        description="Search Arxiv for academic papers. Use this for research or latest AI trends.",
    )

    # Initialize the Agent
    # We pass 'tools' as a list directly into the constructor
    agent = ReActAgent(tools=[arxiv_tool], llm=llm, verbose=True)

    return agent
