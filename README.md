# O-RAN Research Agent

A chat agent for telecom literature review. Ask it about O-RAN, 3GPP or 6G topics and it searches a local library of specifications and papers. If the library doesn't cover the question, it can download new documents and index them.

It combines three pieces:

- **A ReAct agent** (LlamaIndex) running on Google Gemini, which decides when to search the library and when to fetch something new.
- **A RAG pipeline** that parses PDF, DOCX and Markdown files, captions diagrams with Gemini, and stores embeddings in ChromaDB.
- **An MCP server** that exposes five document crawlers as tools.

## How it works

```mermaid
flowchart LR
    User([User]) <--> UI[Streamlit app]
    UI <--> Agent[ReAct agent]
    Agent <--> Gemini[Gemini API]
    Agent -->|question| RAG[RAG query tool]
    Agent -->|fetch| MCP[MCP server]
    MCP --> Sources[(arXiv, 3GPP, O-RAN,<br/>OAI, OpenAlex)]
    MCP -->|saves files| Data[main/rag/data]
    UI -->|uploads| Data
    Data --> Ingest[Parse, caption, chunk, embed]
    Ingest --> Chroma[(ChromaDB)]
    RAG <--> Chroma
```

### Crawler tools

| Tool | Source | Method |
| --- | --- | --- |
| `fetch_arxiv_papers` | arXiv | Official API, newest first |
| `fetch_3gpp_spec` | 3GPP file server | Finds the latest version for a release and unzips it |
| `fetch_oran_specs` | O-RAN Alliance portal | Headless Chrome through Selenium |
| `fetch_oai_docs` | OpenAirInterface GitLab | GitLab REST API |
| `fetch_openalex_papers` | OpenAlex | Open-access papers, with an optional publisher filter |

### Ingestion

1. PDFs are converted to Markdown with PyMuPDF4LLM, which keeps tables and extracts images. DOCX and Markdown files are read as text.
2. Gemini describes each extracted image, and the description replaces the image in the text so diagrams become searchable.
3. Text is split by heading, then into chunks of about 800 characters. Long tables are split by row, with the header repeated in each chunk.
4. Each chunk carries metadata: source file, organization, document ID, type, version and year.

Before each library search, the app compares the index with the files in `main/rag/data/`. It embeds only new or changed chunks and removes chunks whose file is gone, so uploads and downloads are searchable on the next question. An interrupted build continues from the last saved batch.

Parsed text and image captions are cached by file hash, so unchanged files are not parsed or captioned again.

## Getting started

You need:

- Python 3.10 or newer (tested on 3.12)
- A [Gemini API key](https://aistudio.google.com/apikey)
- Google Chrome, only for `fetch_oran_specs`

```sh
git clone https://github.com/bryanherdianto/oran-research-agent.git
cd oran-research-agent

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # then set GEMINI_API_KEY

streamlit run main/app.py
```

The app opens at <http://localhost:8501>.

> [!NOTE]
> The repo ships with three arXiv papers as sample documents. O-RAN and 3GPP specifications are not included. Ask the agent to fetch the ones you need, or upload your own copies. Full specifications can be large: 3GPP TS 38.331 alone produces about 6,400 chunks to embed, which uses paid API quota.

## Configuration

Settings are read from `.env`.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | Yes | | Gemini API authentication |
| `GEMINI_MODEL` | No | `gemini-3.8-flash` | Reasoning, answers and image captions |
| `GEMINI_EMBED_MODEL` | No | `gemini-embedding-001` | Document and query embeddings |
| `OPENALEX_EMAIL` | No | | Contact address sent to OpenAlex |

Each embedding model gets its own index, so changing `GEMINI_EMBED_MODEL` embeds the library again on the next question.

## Usage

Example prompts:

- "Fetch 3GPP TS 38.331 for Release 18 and explain RRC connection re-establishment."
- "Fetch the latest arXiv papers on O-RAN energy saving and summarize them."
- "Download the O-RAN WG1 slicing specs and list the main use cases."

The status panel shows each tool call while the agent works. From the sidebar you can:

- **Upload documents** in PDF, DOCX or Markdown.
- Turn on **Fast Ingestion** to skip image captioning.
- **Force Rebuild Index** to parse and embed everything from scratch. You need this only to caption images that were skipped by Fast Ingestion or failed the first time.
- **Clear Chat History**.

## Project structure

```text
main/
├── app.py               Streamlit interface
├── agent_engine.py      Agent setup and system prompt
├── rag/
│   ├── llm.py           Gemini models and image captioning
│   ├── index.py         Parsing, chunking and indexing
│   ├── query_tool.py    Library search exposed as an agent tool
│   └── data/            Documents the agent can search (new files are git-ignored)
└── telecom_mcp/
    ├── server.py        MCP server with the crawler tools
    └── client_tools.py  Starts the server and loads its tools
```

## Known limitations

- **Each question stands alone.** Earlier messages stay on screen but are not sent to the agent.
- **Crawlers depend on external sites.** Changes to the 3GPP or O-RAN pages can break them.
- **Answers can be wrong.** Check them against the source document before relying on them.

## Built with

[LlamaIndex](https://www.llamaindex.ai/), [Gemini API](https://ai.google.dev/), [Model Context Protocol](https://modelcontextprotocol.io/), [ChromaDB](https://www.trychroma.com/), [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm) and [Streamlit](https://streamlit.io/).

The sample papers belong to their respective authors.
