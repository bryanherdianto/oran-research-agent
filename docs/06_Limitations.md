# Limitations

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/01/18 17.00`

## References

- [MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/abs/2310.08560)
- [AIOS: LLM Agent Operating System](https://arxiv.org/abs/2403.16971)
- [RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval](https://arxiv.org/abs/2401.18059)
- [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172)
- [Ring Attention with Blockwise Transformers for Near-Infinite Context](https://arxiv.org/abs/2310.01889)

## Table of Contents

- [Introduction](#introduction)
- [Core Limitations](#core-limitations)
  - [The Shallow Vision Problem](#the-shallow-vision-problem)
  - [Semantic Redundancy](#semantic-redundancy)
  - [Lost in the Middle](#lost-in-the-middle)
  - [Lack of Multi-Hop Reasoning](#lack-of-multi-hop-reasoning)
- [Document Screenshot RAG](#document-screenshot-rag)
- [Simple Test Approaches](#simple-test-approaches)
  - [Basic MCP Implementation](#basic-mcp-implementation)
  - [Basic RAG Implementation](#basic-rag-implementation)

## Introduction

This document outlines the known limitations of the current MCP-based literature review tool and contrasts them with state-of-the-art solutions such as MemGPT, RAPTOR, and Ring Attention. The current implementation uses a Naive RAG approach with summary-based indexing. This results in high precision on broad queries but low recall on specific technical details, and a lack of multi-hop reasoning capabilities.

## Core Limitations

### The Shallow Vision Problem

Some implementations only use `result.summary` rather than the full paper content. ArXiv abstracts are essentially marketing pitches that contain claims like "We achieved SOTA results" but rarely include the supporting evidence such as hyperparameters, exact tables, edge cases, or negative results. As a result, the AI can tell you what a paper is about, but cannot explain how it works or why it is better.

The solution is not to stuff the entire paper into the context window. Instead, the standard approach involves chunking the full-text into smaller pieces (approximately 512 tokens each), indexing each chunk separately with metadata (paper ID, section, page number), and retrieving only the relevant chunks rather than the whole paper.

**Future Solutions:**

- **Full-Text Parsing:** Fetch the PDF and use a PDF-to-Text tool (like Nougat or PyPDF) to chunk the entire technical section.
- **Hierarchical Retrieval (RAPTOR):** Build a tree structure of abstracts so the AI can drill down from the summary to the specific proof.
- **Ring Attention:** Extend the context window to 1M+ tokens by distributing attention across GPUs.

### Semantic Redundancy

When querying for a popular topic such as "RAG optimization," the top-k retrieved papers often share nearly identical introduction sections. Vector embeddings for common phrases like "Introduction to RAG" look identical across different papers. The retriever fills the context window with multiple versions of the same background information, crowding out the unique novel contributions of other papers. The symptom is that the AI repeats general knowledge rather than citing specific differences between papers.

**Future Solution:**

- **Maximal Marginal Relevance (MMR):** Rerank search results to penalize redundancy. If Document A is selected, Document B is down-ranked if it is too similar to A, even if it matches the query well.

### Lost in the Middle

Simply increasing `top_k` to 20 or 50 to capture more papers leads to attention dilution. LLMs have a U-shaped attention curve where they pay attention to the first few tokens (the instruction) and the last few tokens (the most recent context). Information buried in the middle of a 20-paper context block is often ignored or hallucinated. The symptom is that the AI misses key contradictions found in papers listed in the middle of the retrieved set.

**Future Solution:**

- **Virtual Context Management (MemGPT):** Treat the context window as RAM and the vector database as disk storage. The LLM must explicitly page in specific sections of a paper when needed and page out irrelevant ones, rather than dumping everything into the context at once.

### Lack of Multi-Hop Reasoning

The current system retrieves papers as isolated chunks and does not model citations or relationships. A literature review is fundamentally a graph, not a list. Paper A might refute Paper B while Paper C improves upon Paper A. A standard vector search only finds similarity, not causality or lineage. The symptom is that the AI cannot answer questions like "How has the approach to context windows evolved since 2023?" because it lacks the chronological citation links.

**Future Solution:**

- **GraphRAG / Knowledge Graphs:** Store papers as nodes in a graph database (such as Neo4j) with edges representing citations. Retrieval traverses these edges to find ancestor and descendant papers.

## Document Screenshot RAG

One approach to reduce hallucination is Document Screenshot RAG (DSH RAG). This method captures visual screenshots of each document page, allowing the AI to read content exactly as it appears. The accuracy is high because the AI sees the original formatting, tables, and figures. However, the bottleneck is processing time, which can reach up to 20 minutes for large documents. A potential optimization is to only screenshot pages that are likely to contain the answer, rather than processing the entire document.

## Simple Test Approaches

### Basic MCP Implementation

This implementation creates an **Agentic RAG** pipeline using LlamaIndex. While the crawler tools in [tests/mcp_server/mcp_crawlers.py](tests/mcp_server/mcp_crawlers.py) are decorated with `FastMCP` for protocol compatibility, the current agent in [tests/mcp_server/query.py](tests/mcp_server/query.py) integrates them via the **Python native pattern** using `FunctionTool`.

The `ReActAgent` orchestrates research by dynamically calling these tools to download PDFs from ArXiv, 3GPP, and O-RAN portals. It also utilizes a specialized `read_file_content` tool to parse the downloaded documents into the LLM's context.

**Weaknesses:**

1. **Protocol Bypass:** Although `FastMCP` is initialized, the system currently bypasses the JSON-RPC protocol by importing functions directly. This limits the ability to run the crawlers in isolated environments or different languages.
2. **Local Dependency Coupling:** The main agent environment must install all "heavy" crawler dependencies (Selenium, Chrome WebDriver, etc.), which would be unnecessary in a true Client-Server MCP setup.
3. **Stateless indexing:** The system downloads files to a local `data/` directory but rebuilds the `VectorStoreIndex` from scratch for each run, leading to high latency during repeated queries.
4. **Agent Loop Latency:** The `ReAct` reasoning loop induces significant overhead as the model must "think" before every action, which can be slow and costly for complex multi-tool sequences.

### Basic RAG Implementation

This implementation creates a local PDF-based RAG pipeline using LlamaIndex and Gemini. The [tests/basic_rag/index.py](tests/basic_rag/index.py) module reads all PDF files from a local `data/` folder using `SimpleDirectoryReader`, which automatically parses and chunks the PDF content. These chunks are embedded using Gemini's `text-embedding-004` model and stored in an in-memory `VectorStoreIndex`. When a user asks a question via [tests/basic_rag/query.py](tests/basic_rag/query.py), the system retrieves the top 3 most similar chunks and sends them to Gemini (`gemini-2.5-flash`) to generate a synthesized answer.

**Weaknesses:**

1. **No Persistence:** The index is rebuilt from scratch on every query, requiring re-parsing and re-embedding on each run. This is inefficient and consumes excessive API credits.
2. **Default Chunking:** By using LlamaIndex's default chunking strategy, the system may split documents in the middle of sentences or tables, losing critical context at the boundaries.
3. **Lack of Re-ranking:** Results are based purely on semantic similarity. Without a re-ranker (like `FlashRank` or `MMR`), irrelevant but semantically close chunks can "crowd out" the correct answer.
4. **No Metadata Filtering:** Chunks lack structured metadata such as page numbers or section headers. This makes it impossible to perform specific searches (e.g., "search only in Section 3") or trace answers back to their exact source page.
5. **No Citation Output:** The system does not display source nodes, making it difficult for the user to verify the answer or catch hallucinations.
