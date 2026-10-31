import os
import sys
from llama_index.core.agent.workflow import ReActAgent
from llama_index.tools.mcp import BasicMCPClient, McpToolSpec
from llama_index.core.tools import FunctionTool
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex

# Ensure docx2txt (via DocxReader) is available for .docx files
try:
    from llama_index.readers.file import DocxReader, PyMuPDFReader
except ImportError:
    DocxReader = None
    PyMuPDFReader = None
from llm import get_llm


def query_document_content(file_path: str, question: str) -> str:
    """Search inside a specific downloaded document for answers."""
    try:
        abs_path = os.path.abspath(file_path)
        if not os.path.exists(abs_path):
            return f"Error: File not found at {abs_path}"

        # Initialize explicit loaders to use libraries like docx2txt and pypdf
        file_extractor = {}
        if DocxReader:
            file_extractor[".docx"] = DocxReader()
        if PyMuPDFReader:
            # PyMuPDF is often more robust than basic pypdf
            file_extractor[".pdf"] = PyMuPDFReader()

        reader = SimpleDirectoryReader(
            input_files=[abs_path], file_extractor=file_extractor
        )
        docs = reader.load_data()
        index = VectorStoreIndex.from_documents(docs)
        query_engine = index.as_query_engine()
        response = query_engine.query(question)
        return str(response)
    except Exception as e:
        return f"Error searching in {file_path}: {str(e)}"


async def get_agentic_researcher():
    llm = get_llm()

    # 1. Resolve the absolute path to your MCP server
    current_dir = os.path.dirname(os.path.abspath(__file__))
    mcp_path = os.path.join(current_dir, "mcp_crawlers.py")

    # If you are running from the root but files are in a subfolder:
    if not os.path.exists(mcp_path):
        mcp_path = os.path.join(current_dir, "tests", "mcp_server", "mcp_crawlers.py")

    # 2. Initialize the client with environment inheritance
    mcp_client = BasicMCPClient(sys.executable, args=[mcp_path], env=os.environ.copy())

    mcp_spec = McpToolSpec(client=mcp_client)

    # Automatically discover tools
    mcp_tools = await mcp_spec.to_tool_list_async()

    # 3. Add the local RAG tool
    search_tool = FunctionTool.from_defaults(
        fn=query_document_content,
        name="search_inside_file",
        description="Search for specific information inside a downloaded document.",
    )

    # Initialize the Agent
    agent = ReActAgent(
        tools=[*mcp_tools, search_tool],
        llm=llm,
        verbose=True,
    )

    return agent
