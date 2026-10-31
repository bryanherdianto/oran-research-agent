# MCP Implementation

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/01/30 17.00`

## References

- [Model Context Protocol (MCP) Tools](https://modelcontextprotocol.info/docs/concepts/tools/)
- [Model Context Protocol (MCP) Resources](https://modelcontextprotocol.info/docs/concepts/resources/)
- [Model Context Protocol (MCP) Resource Templates](https://modelcontextprotocol.io/specification/2025-11-25/server/resources)
- [Model Context Protocol (MCP) Security Best Practices](https://modelcontextprotocol.io/specification/draft/basic/security_best_practices)

## Table of Contents

- [Core Concepts](#core-concepts)
  - [Tools vs. Resources](#tools-vs-resources)
- [Real-Time Resource Pattern](#real-time-resource-pattern)
  - [On-Demand Fetching](#on-demand-fetching)
- [Security and Constraints](#security-and-constraints)
  - [Tool Execution Policies](#tool-execution-policies)
- [Tool Explanations](#tool-explanations)
  - [search_academic_journals](#search_academic_journals)
  - [fetch_latest_3gpp_spec](#fetch_latest_3gpp_spec)
  - [get_full_text](#get_full_text)
- [Tests](#tests)
  - [Overview](#overview)
  - [Execution Flow](#execution-flow)
  - [Weaknesses](#weaknesses)
  - [Tool Results](#tool-results)
  - [Absolute Path Problem](#absolute-path-problem)

## Core Concepts

### Tools vs. Resources

In the Model Context Protocol (MCP) architecture, we distinguish between two primary building blocks (primitives):

#### Tools (Actions)

Tools are like **apps or functions** that the AI can choose to run.

- **Definition**: Executable functions that the LLM can call.
- **Control Flow**: The AI model decides when to use a tool based on the conversation.
- **Behavior**: **Active**. Tools take input (arguments), perform a task (like a calculation or search), and return an answer.
- **Example**: `search_academic_journals(query='5G')`
- **Best For**: Tasks that require specific parameters or need to "do" something (like sending an email or searching a database).

#### Resources (Data)

Resources are like **files or books** that the AI can read.

- **Definition**: Read-only data sources identified by a unique address (URI).
- **Control Flow**: The developer or the user usually provides these to the AI at the start, or the AI can request them if it knows the address.
- **Behavior**: **Passive**. They act as the AI's "filesystem," providing direct access to information without needing a search.
- **Example**: `spec://3gpp/38.331` (a direct link to a document).
- **Best For**: Loading large documents, specific file references, or "sources of truth" that shouldn't change.

**Why this matters:**
For this project, we define technical specifications as **Resources** (e.g., `spec://3gpp/...`). This allows the AI to treat them as stable files it can read whenever it needs. If we made them **Tools**, the AI would have to "guess" which tool to call. By using Resources, we "pin" the exact document to the AI's memory, ensuring it always has the right context.

## Real-Time Resource Pattern

### On-Demand Fetching

To ensure the AI always has the most current information, we use an **On-Demand Fetching** strategy for technical specifications. Instead of relying on a potentially outdated local database (a "stale DB"), the system fetches the document in real-time when it is requested.

**How it works:**
When the AI needs to read a 3GPP specification like `38.331`, it calls the resource `spec://3gpp/38.331`. Behind the scenes, the MCP server:

1. Checks the latest version available on the 3GPP FTP server.
2. Downloads and parses the document (if it isn't already cached).
3. Provides the clean, readable text directly to the AI's context.

This ensures that the AI's answers are always based on the very latest technical standards, not on information from months ago.

## Security and Constraints

### Tool Execution Policies

Safety and security are critical when allowing an AI to execute tools or access external data. We implement the following policies:

- **Restricted Access**: Tools can only access specific, pre-approved domains (like ArXiv or the 3GPP FTP) to prevent the AI from visiting dangerous websites.
- **Read-Only Resources**: All resources provided to the AI are read-only. The AI can read the data, but it cannot change or delete the original source files.
- **Execution Logging**: Every time a tool is used, the system keeps a detailed log of what the AI asked for and what information it received. This helps developers monitor and debug the system.

## Tool Explanations

### search_academic_journals

Searches for research papers on platforms like ArXiv. It allows the AI to find the latest academic studies on networking and communication.

### fetch_latest_3gpp_spec

A tool used to identify the most recent version of a specific 3GPP document. This is usually the first step before the AI reads the full text via a Resource.

### get_full_text

The core Resource handler that retrieves the actual content of a document (either from a local file or an online source) and presents it to the AI.

## Tests

### Overview

The current implementation in [tests/mcp_server/](tests/mcp_server/) demonstrates a fully decoupled **MCP Client-Server** architecture for telecom research.

#### 1. The MCP Server ([tests/mcp_server/mcp_crawlers.py](tests/mcp_server/mcp_crawlers.py))

Acts as the "Hands" of the system. It uses the `FastMCP` framework to expose a suite of specialized tools:

- **`fetch_arxiv_papers`**: Queries and downloads academic PDFs.
- **`fetch_3gpp_spec`**: Navigates the 3GPP FTP file structure to retrieve specific technical standards.
- **`fetch_oran_specs`**: Uses Selenium to scrape dynamic O-RAN Alliance portals.
- **`fetch_oai_docs`**: Crawls OpenAirInterface GitLab repositories for implementation docs.
- **`fetch_openalex_papers`**: Searches for open-access IEEE/ACM papers.

#### 2. The MCP Client & Agent ([tests/mcp_server/query.py](tests/mcp_server/query.py))

Acts as the "Nervous System". Instead of importing functions directly, it uses `McpToolSpec` to connect to the crawler server over JSON-RPC.

- **Dynamic Tool Discovery**: The agent automatically "discovers" all search tools provided by the server at runtime.
- **Local Helper Tools**: Includes a `read_file_content` tool that allows the LLM to process the text inside the downloaded files via `SimpleDirectoryReader`.

#### 3. Orchestration & Brain

- **[tests/mcp_server/llm.py](tests/mcp_server/llm.py)**: Configures the global `Settings` to use `gemini-2.5-flash-lite` and `text-embedding-004`.
- **[tests/mcp_server/main.py](tests/mcp_server/main.py)**: The entry point that initializes the async loop and runs the `ReActAgent` against complex telecom queries.
- **[tests/mcp_server/index.py](tests/mcp_server/index.py)**: Provides the foundation for moving from pure context-injection to **Vector RAG** by converting downloaded PDFs into a `VectorStoreIndex`.

### Execution Flow

1. User asks a question in `main.py`.
2. Agent in `query.py` connects to the `mcp_crawlers.py` server.
3. Server returns the available tools via the MCP protocol.
4. LLM decides which crawler to use; the Agent executes it via JSON-RPC.
5. The downloaded file path is returned; the `read_file_content` tool feeds the text to the LLM.
6. The LLM generates the final research summary.

### Weaknesses

- **No retries or backoff** when external sites (3GPP FTP, O-RAN portal, GitLab API, OpenAlex) are slow or block our scrapers, so transient network failures may abort an agent run.
- **Selenium dependency is heavy**: the O-RAN crawler requires Chrome + chromedriver and headless browsing, which makes the MCP subprocess large and slower to start compared to pure HTTP clients.
- **Lack of authentication/credentials management**: all crawler tools call public endpoints without secrets, so we cannot access gated resources or rotate API keys centrally from the agent side.
- **Agent tooling is still synchronous during initialization**: discovery happens via `await mcp_spec.to_tool_list_async()`, but long downloads still block the single agent loop, so a stuck network call ties up the whole research session.
- **No observability on per-tool success/failure** beyond logged messages; there is no structured telemetry data or retries to allow the user to respond when a tool repeatedly fails.

### Tool Results

![FastMCP GUI](https://i.imgur.com/aGtkb6d.png)

Using the **FastMCP Inspector**, I can individually test each specialized crawler before integrating them into the agent's workflow. This validation process confirms that most tools are functioning correctly, successfully reaching external sources and managing file downloads. This can be done by running: (It's important to not use Windows escape characters like `\` in the path)

```bash
mcp dev tests/mcp_server/mcp_crawlers.py
```

**Key features verified during testing:**

- **Robust 3GPP Fetching**: The tool successfully navigates the 3GPP FTP structure, identifies the latest version of a specification, downloads the archive, and extracts the contents while cleaning up source `.zip` files.
- **Dynamic Scrapers**: The O-RAN Selenium crawler correctly handles JavaScript-rendered content to retrieve specifications that are not reachable via simple HTTP requests.
- **Data Organization**: All retrieved documents are automatically sorted into the `data/` folder (e.g., `data/3gpp`, `data/oran`, `data/arxiv`), providing a structured dataset for the RAG pipeline.

The results of these scraping sessions are visible in the local workspace [data/](data/) folder.

### Absolute Path Problem

![Absolute Path Fix](https://i.imgur.com/sBzV4N4.png)

The MCP server initialization was updated to resolve a failure where the `BasicMCPClient` could not locate the crawler script when invoked by an LLM agent. Previously, the code used `os.path.abspath()` on a relative string, which relied on the process's Current Working Directory (CWD). While this worked within the FastMCP GUI environment, it failed in agentic workflows where the execution context differed. The new implementation anchors the search path to the physical location of the source file using `os.path.dirname(os.path.abspath(__file__))`, ensuring the server path remains consistent regardless of where the command is executed.

To further increase reliability, the fix introduces a conditional fallback mechanism that checks both the local directory and the `tests/mcp_server/` subdirectory. Additionally, the subprocess execution was hardened by replacing the generic `"python"` command with `sys.executable` to ensure the server runs within the same virtual environment. By using `env=os.environ.copy()`, the MCP server now inherits critical environment variables and API keys from the parent process, preventing authentication and configuration errors during runtime.
