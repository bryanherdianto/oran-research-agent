# O-RAN Research Agent

A chat agent for telecom literature review. Ask it about O-RAN, 3GPP or 6G topics and it searches a local library of specifications and papers. If the library doesn't cover the question, it can download new documents and index them.

It combines four pieces:

- **A tool-calling agent** (LlamaIndex) running on Google Gemini, which decides when to search the library and when to fetch something new.
- **A RAG pipeline** that parses PDF, DOCX and Markdown files, can caption diagrams with Gemini, stores embeddings in ChromaDB, and finds passages with semantic search.
- **An MCP server** that exposes five document crawlers as tools.
- **A React and TypeScript chat interface**, backed by a small FastAPI server.

## How it works

![Architecture diagram. The user talks to a React chat, which talks to a FastAPI server and a LlamaIndex agent running on Gemini. The agent sends questions to the RAG query tool, which searches ChromaDB, and fetches documents through an MCP server from arXiv, 3GPP, O-RAN, OAI and OpenAlex. Fetched and uploaded files go to the document library, where they are parsed, captioned, chunked and embedded into ChromaDB.](docs/architecture.png)

Gemini also creates the embeddings, writes the optional diagram captions, and answers from the chunks that the RAG query tool finds. The document library is the `main/rag/data/` folder.

### Crawler tools

| Tool | Source | Method |
| --- | --- | --- |
| `fetch_arxiv_papers` | arXiv | Official API, best match first, or newest first on request |
| `fetch_3gpp_spec` | 3GPP file server | Finds the latest version for a release and unzips it |
| `fetch_oran_specs` | O-RAN Alliance portal | Headless Chrome through Selenium |
| `fetch_oai_docs` | OpenAirInterface GitLab | GitLab REST API |
| `fetch_openalex_papers` | OpenAlex | Open-access papers, with an optional publisher filter |

### Ingestion

1. PDFs are converted to Markdown with PyMuPDF4LLM, which keeps tables and extracts images. DOCX and Markdown files are read as text.
2. Optionally, Gemini describes each diagram, and the description replaces the image in the text so diagrams become searchable. This is off by default because it makes one paid request per diagram. Images under 100 pixels wide or tall are left out, since most are equations and a math-heavy paper has hundreds.
3. Text is split by heading, then into chunks of about 800 characters. Long tables are split by row, with the header repeated in each chunk.
4. Each chunk carries metadata: source file, organization, document ID, type, version and year.

Before each library search, the app compares the index with the files in `main/rag/data/`. It embeds only new or changed chunks and removes chunks whose file is gone, so uploads and downloads are searchable on the next question. An interrupted build continues from the last saved batch.

Parsed text and image captions are cached by file hash, so unchanged files are not parsed or captioned again.

### Library search

The RAG query tool uses semantic search, which compares meaning instead of exact words:

1. The question is embedded with the same Gemini model as the documents.
2. ChromaDB returns the five chunks closest in meaning.
3. Gemini writes an answer from those chunks and passes it to the agent.

## Getting started

You need:

- [uv](https://docs.astral.sh/uv/getting-started/installation/), which also downloads Python 3.12 if you don't have it
- Node.js 22.12 or newer
- A [Gemini API key](https://aistudio.google.com/apikey)
- Google Chrome, only for `fetch_oran_specs`

```sh
git clone https://github.com/bryanherdianto/oran-research-agent.git
cd oran-research-agent

uv venv --python 3.12
uv pip install -r requirements.txt

cp .env.example .env   # then set GEMINI_API_KEY

cd web
npm install
npm run build
cd ..

uv run main/api.py
```

Open <http://localhost:8000>. After the first setup, `uv run main/api.py` is all you need to start it again. The server has no login, so keep it on your own machine.

To work on the interface with live reload, leave the server running, run `npm run dev` inside `web/`, and open <http://localhost:5173>.

The library starts empty. Ask the agent to fetch documents, or upload your own from the library panel. Either way they are saved in `main/rag/data/` and indexed on your next question.

> Embedding uses paid API quota, and full specifications can be large. 3GPP TS 38.331 alone produces about 6,400 chunks.

## Configuration

Settings are read from `.env`.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | Yes | | Gemini API authentication |
| `GEMINI_MODEL` | No | `gemini-3.8-flash` | Reasoning, answers and image captions |
| `GEMINI_EMBED_MODEL` | No | `gemini-embedding-001` | Document and query embeddings |

Each embedding model gets its own index, so changing `GEMINI_EMBED_MODEL` embeds the library again on the next question.

## Usage

Example prompts:

- "Fetch 3GPP TS 38.331 for Release 18 and explain RRC connection re-establishment."
- "Fetch the latest arXiv papers on O-RAN energy saving and summarize them."
- "Download the O-RAN WG1 slicing specs and list the main use cases."

Each answer lists the steps the agent took, such as a library search or a download, with the result of each step. While new documents are indexed, it shows which file and image it has reached. **Stop** ends a question early, including any indexing. Finished files, captions and chunks are kept, so the next question continues from there.

From the library panel you can:

- **Upload files** in PDF, DOCX or Markdown, and see every document the agent can search.
- **Delete** a document you no longer need. Documents stay in the library between restarts until you do.
- Turn on **Caption diagrams** to make the diagrams in new PDFs searchable. A long document can need hundreds of requests. Captioning stops if Gemini reports that your quota is used up.
- **Rebuild index** to parse and embed everything from scratch. You need this only to caption diagrams in documents that are already indexed: turn on **Caption diagrams** first.

## Project structure

```text
main/
├── api.py               HTTP API, also serves the built interface
├── agent_engine.py      Agent setup and system prompt
├── rag/
│   ├── llm.py           Gemini models and image captioning
│   ├── index.py         Parsing, chunking and indexing
│   ├── job.py           Progress and cancellation for indexing
│   ├── query_tool.py    Library search exposed as an agent tool
│   └── data/            Your documents (created on first run, git-ignored)
└── telecom_mcp/
    ├── server.py        MCP server with the crawler tools
    └── client_tools.py  Starts the server and loads its tools
web/
└── src/                 React chat interface
docs/architecture.png    Architecture diagram shown above
DESIGN.md                Visual design reference for the interface
```

## Known limitations

- **Short chat memory.** The agent sees the last five answered questions in the current chat, but not the search results behind them. A new chat or a page reload clears it.
- **No keyword search.** Semantic search can miss exact codes, such as band `n78` or a table number.
- **Equations are mostly not searchable.** PDF equations are often extracted as images, and the small ones are left out of the index. The text around them is kept.
- **Crawlers depend on external sites.** Changes to the 3GPP or O-RAN pages can break them.
- **Answers can be wrong.** Check them against the source document before relying on them.

## Built with

[LlamaIndex](https://www.llamaindex.ai/), [Gemini API](https://ai.google.dev/), [Model Context Protocol](https://modelcontextprotocol.io/), [ChromaDB](https://www.trychroma.com/), [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm), [FastAPI](https://fastapi.tiangolo.com/) and [React](https://react.dev/).
