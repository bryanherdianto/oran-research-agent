# Agent Logic

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/02/09 17.00`

## References

- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)
- [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903)
- [3GPP Specification Series](https://www.3gpp.org/specifications-technologies/specifications-by-series)

## Table of Contents

- [Prompt Engineering: The RIC Planner](#prompt-engineering-the-ric-planner)
- [The Recursive Research Loop](#the-recursive-research-loop)
- [Version Conflict Handling](#version-conflict-handling)
- [Anti-Hallucination & Guardrails](#anti-hallucination--guardrails)
- [Post-Mortem: Optimizations & Bug Fixes](#post-mortem-optimizations--bug-fixes)
- [Overall Architecture](#overall-architecture)

## Prompt Engineering: The RIC Planner

The heart of the agent is the "RIC Planner" system prompt. Unlike general-purpose assistants, the RIC Planner is constrained to act as a telecommunications research engineer. It uses **System-Level Context** to define its identity and operational boundaries.

### The System Prompt

The agent is initialized with several "Life Laws" in [query.py](tests/mcp_server_v2/query.py) that govern its reasoning:

1. **GROUNDING**: Never state a technical parameter without citing the specific TS (Technical Specification) or ArXiv paper.
2. **TEMPORAL PRIORITY**: In O-RAN/3GPP, newer specs (e.g., Rel-18) always override older research (e.g., 2021 papers) unless the research is about fundamental physics.
3. **RECURSIVE SEARCH**: If a document mentions a sub-specification (e.g., 'See TS 38.331'), the agent is instructed to fetch that sub-spec to provide a complete answer.

## The Recursive Research Loop

The agent operates on a ReAct (Reason + Act) loop. It doesn't just "answer" a question; it builds a multi-step research plan.

1. **Search**: The agent identifies keywords and uses MCP tools like `fetch_oran_specs` or `fetch_arxiv_papers` to gather raw materials.
2. **Read**: It then uses specialized RAG tools like `search_inside_file` to digest the specific content of the downloaded PDFs, looking for exact answers to sub-questions.
3. **Synthesize**: Finally, it combines the snippets from multiple documents into a single, cohesive answer, citing sources for every claim.

If the "Synthesize" step reveals a new technical question (e.g., a missing parameter definition), the loop starts over, making the agent **recursive** and much more thorough than a standard RAG system.

## Version Conflict Handling

One of the biggest challenges in Telecom AI is that standards evolve. A paper written about O-RAN in 2021 might be completely wrong by 2025 because the Working Group (WG) decided on different implementation details.

The RIC Planner handles this via **Metadata Weighting**:

- Every document in the system is tagged with its `publish_year` and `source_org`.
- When the agent finds conflicting information, it checks these tags.
- It is physically forbidden (via the system prompt) from prioritizing a 2021 research finding over a 2025 O-RAN Technical Specification.
- It explicitly calls out these conflicts to the user: _"While early research (2021) suggested architecture X, the latest O-RAN WG1 Spec (2025) has standardized Y."_

## Anti-Hallucination & Guardrails

To prevent the agent from making up "technical-sounding" nonsense, we implement several guardrails:

### Citation Cross-Referencing

The agent is instructed to provide a **"Source Trace"** for every technical fact. If it claims a specific value (like a T310 timer value), it must provide the link or file path where it found that number. If the RAG tool doesn't find a direct match, the agent is forced to say "Information not found" rather than guessing.

### Constrained Output

By using **Strict Schemas** for the MCP tools, we ensure the agent cannot pass messy or invalid parameters to the crawlers. If the agent tries to search for a Release that doesn't exist (e.g., "Rel-99"), the tool schema will fail the request, forcing the agent to correct its own reasoning. This loop between the Agent and the Tool creates a self-healing system that minimizes errors.

## Post-Mortem: Optimizations & Bug Fixes

During the development and integration phase, several critical technical bottlenecks were identified and resolved to ensure the stability and performance of the agentic loop.

### 1. Robust Table Parsing (Character-Aware Hard Breaks)

- **Problem**: Technical specifications frequently contain markdown tables with exceptionally long descriptive rows. These rows sometimes exceeded the `chunk_size` limit, causing the splitter to enter an infinite loop or create nodes that exceeded the LLM's context window.
- **Fix**: Implemented a "hard break" mechanism in the table-splitting logic. The system now flushes current lines and performs character-balanced splitting on oversized rows, ensuring every chunk remains within the token budget.

### 2. Subprocess Management (MCP Singleton Pattern)

- **Problem**: The Streamlit frontend re-runs the entire script on every user interaction. Without safeguards, this was spawning multiple instances of the MCP server, leading to "orphaned" processes and file-system locks on the document cache.
- **Fix**: implemented a **Singleton Pattern** for the `BasicMCPClient`. By using a global instance and registering an `atexit` cleanup handler, we ensure only one MCP process exists per session and is gracefully terminated on exit.

### 3. Latency Reduction (In-Memory Index Caching)

- **Problem**: The RAG tool was scanning the entire data directory and re-reading the Chroma database for every individual step in the agent's reasoning process, adding several seconds of overhead to every query.
- **Fix**: Added an in-memory `_GLOBAL_INDEX` cache in the query module. The system now performs a single directory scan during the first tool call and holds the index in memory for the duration of the session, making subsequent reasoning steps nearly instantaneous.

### 4. Incremental Ingestion (The Upsert Strategy)

- **Problem**: The initial design deleted and rebuilt the entire Chroma collection whenever a single new file was added. For a large library of papers, this meant re-embedding and re-captioning (via Moondream) every existing document.
- **Fix**: Transitioned to an **Incremental Ingestion** model. The indexer now detects existing collections and performs an "upsert" operation—only processing, chunking, and embedding files that are not already present in the document cache or have been modified.

## Overall Architecture

The system follows a modular **Agentic RAG** architecture, orchestrated by LlamaIndex and accessible via a Streamlit UI.

### 1. The Core Brain (Agent Engine)

- **Framework**: LlamaIndex `ReActAgent` (Workflow-based).
- **Model**: `llama3.1:8b` (via Ollama).
- **Prompting Strategy**: A specialized system prompt guides the agent to act as a "Telecom Researcher," prioritizing RAG for existing knowledge and MCP for acquiring new data.
- **Tools**: The agent has access to a dynamic toolset combining local retrieval and web capabilities.

### 2. The Knowledge Base (Enhanced RAG)

The `main/rag` module serves as the agent's long-term memory.

- **Ingestion**: Recursive scanning of `main/rag/data/` to pick up files downloaded by MCP.
- **Chunking Strategy**:
  - **Smart Text Splitting**: 800-char chunks with 50-char overlap.
  - **Table-Aware**: Row-based chunking preserves markdown table headers.
- **Multimodal**: Uses **Moondream** (VLM) captioning to convert technical diagrams and charts into searchable text descriptions.
- **Storage**: Local ChromaDB vector store with `nomic-embed-text` encodings.

### 3. The Sensory System (Telecom MCP)

The `main/telecom_mcp` module provides live access to external standard bodies.

- **Server**: A `FastMCP` server running local Python crawlers.
- **Capabilities**:
  - **ArXiv**: Fetches latest academic papers.
  - **3GPP**: Browses FTP servers for specific Technical Specifications (TS).
  - **O-RAN**: Scrapes the O-RAN Alliance specifications portal.
  - **OpenAirInterface**: Queries GitLab API for documentation.
- **Integration**: The agent controls this server via the Model Context Protocol (MCP), allowing it to "download safety" before querying.

### 4. The User Interface

- **Streamlit**: Provides a synchronous chat interface wrapping the asynchronous agent workflow.
- **Async Handling**: Uses `asyncio` loops to bridge the UI thread and the agent's execution model.
- **Feedback**: Displays the agent's reasoning steps and tool outputs (e.g., "Downloading file...", "Querying RAG...").
