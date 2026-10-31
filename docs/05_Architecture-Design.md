# Architecture Design

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/01/18 17.00`

## References

- [A Complete Guide to Implementing Hybrid RAG](https://medium.com/aingineer/a-complete-guide-to-implementing-hybrid-rag-86c0febba474)

## Table of Contents

- [Technology Stack](#technology-stack)
  - [FastMCP](#fastmcp)
  - [LlamaIndex](#llamaindex)
  - [FlashRank](#flashrank)
  - [PyMuPDF (fitz)](#pymupdf-fitz)
  - [API & Web Interaction](#api--web-interaction)
  - [Vector Database: ChromaDB](#vector-database-chromadb)
- [API & Data Source Definition](#api--data-source-definition)
  - [Resource Availability Matrix](#resource-availability-matrix)
  - [IEEE Cost Mitigation Strategy](#ieee-cost-mitigation-strategy)
- [Data Ingestion Pipeline](#data-ingestion-pipeline)
- [Multi-Source Retrieval Strategy](#multi-source-retrieval-strategy)
- [O-RAN to AI Mapping Architecture](#o-ran-to-ai-mapping-architecture)
- [Unified Metadata Schema](#unified-metadata-schema)
- [Local LLM & Embedding](#local-llm--embedding)
  - [The Reasoning Engine: Llama 3.1 8B](#the-reasoning-engine-llama-31-8b)
  - [The Embedding Model: nomic-embed-text](#the-embedding-model-nomic-embed-text)

## Technology Stack

### FastMCP

FastMCP is used as the core framework for the Model Context Protocol (MCP) server. It simplifies complex protocol definitions using Python decorators and includes a built-in inspector for testing server tools and resources via a web interface before LLM integration.

### LlamaIndex

LlamaIndex is selected as the primary RAG framework due to its data-centric design:

- **Data-Centric Architecture:** Unlike action-oriented frameworks, LlamaIndex focuses on hierarchical indexing, making it ideal for structured literature reviews.
- **Hierarchical Retrieval:** It supports "Recursive Retrieval," allowing the agent to browse document summaries before diving into specific technical sections or tables within 3GPP/O-RAN specifications.
- **First-Class Metadata:** Tightly integrated with the vector store, enabling granular filtering by year, organization, or document version.

### FlashRank

FlashRank is implemented as a "Re-ranker" to enhance retrieval precision. After fetching initial candidates from the vector store, FlashRank prioritizes the most contextually relevant documents, significantly reducing the risk of LLM hallucinations.

### PyMuPDF (fitz)

PyMuPDF is utilized for high-accuracy PDF parsing. It is specifically chosen for its ability to handle double-column academic layouts and complex technical tables (e.g., IEEE/ACM papers) while maintaining the correct reading order.

### API & Web Interaction

- **arxiv:** Provides programmatic access to research pre-prints and metadata.
- **httpx:** An asynchronous HTTP client used for non-blocking API calls within the MCP tools.
- **beautifulsoup4:** Used for parsing HTML content from O-RAN and OAI portals when direct APIs are unavailable.
- **ftplib:** A standard Python library used to navigate and download specifications from the 3GPP FTP server.

### Vector Database: ChromaDB

ChromaDB is the primary vector database for the RAG pipeline, chosen for several key reasons:

- **Rich Metadata Filtering:** It efficiently handles complex queries (e.g., "Find 38.331 specs from 2024") through built-in filtering mechanisms.
- **Ease of Persistence:** It offers a simple persistence mechanism to a local directory, ensuring the data remains "batteries-included" without complex external dependencies.

To download and use it with LlamaIndex, run the following command:

```bash
pip install llama-index-vector-stores-chroma chromadb
```

## API & Data Source Definition

### Resource Availability Matrix

| Resource                | Access Type        | Cost       | Primary Use                                                              |
| :---------------------- | :----------------- | :--------- | :----------------------------------------------------------------------- |
| **3GPP FTP**            | Open (Public)      | **Free**   | Downloading technical specs, meeting reports, and TDocs.                 |
| **O-RAN API**           | Spec / Open Source | **Free\*** | Reading interface definitions (E2, O1) or using O-RAN SC code.           |
| **OAI GitLab**          | Open Source        | **Free**   | Cloning/forking OpenAirInterface code (5G/LTE stack).                    |
| **ArXiv API**           | Open Access        | **Free**   | Searching and downloading pre-print papers (metadata + PDF).             |
| **ACM Digital Library** | Open Access        | **Free**   | Reading/downloading papers (Fully Open Access as of Jan 2026).           |
| **IEEE Xplore API**     | Commercial         | **Paid**   | Text mining or bulk metadata retrieval. _See mitigation strategy below._ |

> Note on O-RAN: Public specifications are free; contributing or accessing "Work in Progress" documents often requires membership.

### IEEE Cost Mitigation Strategy

Since IEEE Xplore API access is restricted or paid, the following alternatives will be used to locate free, legal versions of required papers:

1. **Aggregators:** Use **Semantic Scholar** or **OpenAlex** APIs to find Author Accepted Manuscripts (AAM) hosted on other servers.
2. **Browser Tools:** Utilize extensions like **Unpaywall** to automatically check for free versions in university repositories during manual browsing.

Additionally, headless browser automation (e.g., Playwright, Puppeteer, or Selenium) may be utilized for automated data collection, provided it conforms to legal constraints and institutional access policies.

## Data Ingestion Pipeline

![Data Ingestion Pipeline](/assets/rag-ingestion-pipeline.png)

The ingestion pipeline automates the transformation of raw technical documents into a searchable "knowledge base." This process follows architectural principles that prioritize document structure and technical accuracy:

1. **Source Discovery:** Specialized connectors interface with the **3GPP FTP** server (for Technical Specifications and Meeting Reports) and the **ArXiv API** (for academic pre-prints). This ensures the agent targets official standards and peer-reviewed research.
2. **Parsing & Structural Extraction:** Using **PyMuPDF**, the system performs layout-aware extraction. This is critical for 3GPP and IEEE documents to ensure that double-column text, headers, and tabular data are extracted in the correct logical reading order.
3. **Contextual Chunking:** The extracted text is processed using **Recursive Character Splitting**. By utilizing intelligent delimiters (e.g., Markdown headers, paragraphs, and sub-clauses), the system maintains technical context within specified token limits, minimizing information loss at chunk boundaries.
4. **Vectorization & Storage:** Chunks are vectorized using the `models/text-embedding-004` model via the **Gemini API**. These high-dimensional embeddings are then indexed in **ChromaDB** with rich metadata, allowing for fast semantic retrieval.

## Multi-Source Retrieval Strategy

![Multi-Source Retrieval](/assets/hybrid-rag.png)

To balance system speed with information accuracy, the agent utilizes a **Hybrid Retrieval** architecture:

- **Static RAG (Depth):** This pathway performs a semantic search against the pre-indexed **ChromaDB** vector store. It is optimized for analyzing large volumes of historical papers and established standards (e.g., "Summarize the evolution of split 7.2 over the last 3 years").
- **Live Fetching (Freshness):** When a user requests information on the "latest version" of a specific spec (e.g., TS 38.331), or a "Work Item" in progress, the agent utilizes a dedicated **MCP Tool**. This tool fetches the live file directly from 3GPP/OAI repositories, bypassing the database to prevent the retrieval of stale or outdated information.

## O-RAN to AI Mapping Architecture

The system architecture mirrors the O-RAN disaggregated logic to ensure modularity and interoperability:

- **Non-Real-Time RIC (Orchestrator):** The core LLM (Gemini) acts as the Non-RT RIC, handling long-term planning, research goal decomposition, and synthesis of final reports.
- **Near-Real-Time RIC (Controller):** The MCP Server acts as a Near-RT RIC, executing specialized tools (xApps) for real-time data fetching and indexing.
- **E2 Interface (Standardized Protocol):** The **Model Context Protocol (MCP)** serves as the standardized interface, allowing the "Controller" and "Orchestrator" to communicate via a unified schema.

## Unified Metadata Schema

To ensure consistent retrieval across different source types, all entries in ChromaDB follow a standardized metadata structure:

| Key            | Example Value           | Description                                          |
| :------------- | :---------------------- | :--------------------------------------------------- |
| `source_org`   | `3GPP` or `ArXiv`       | The organization that published the document.        |
| `doc_id`       | `TS 38.331`             | The official document ID or DOI.                     |
| `category`     | `Standard` or `Journal` | Classifies the document for better filtering.        |
| `version`      | `18.1.0`                | The release version (crucial for specs).             |
| `publish_year` | `2024`                  | Used for chronological filtering and synthesis.      |
| `access_url`   | `ftp://...`             | The direct link to the source document for citation. |

## Local LLM & Embedding

To ensure strict data privacy and prevent sensitive research data from leaving the local environment, this project utilizes a fully offline RAG stack. By replacing cloud-based providers with local alternatives, we ensure compliance with internal security policies while maintaining high performance—even on hardware with limited storage.

### The Reasoning Engine: Llama 3.1 8B

We use Meta Llama 3.1 (8B), running via Ollama, as our core Large Language Model (LLM). This model was chosen as an upgrade over smaller models like Phi-3.5 to provide more robust reasoning and better stability when handling complex technical documents. With 8 billion parameters, it offers a superior understanding of the nuances in 3GPP and O-RAN specifications, ensuring that literature reviews are both accurate and contextually rich while still running efficiently on local hardware.

### The Embedding Model: nomic-embed-text

To prevent data leakage during the vectorization process (converting text into a searchable numerical format), we use `nomic-embed-text` by Nomic AI instead of cloud-based services like OpenAI. This model runs entirely locally, ensuring that document text is processed on-device without ever touching an external server. It offers retrieval performance competitive with industry-standard cloud models, ensuring that our "Local RAG" remains both secure and accurate.
