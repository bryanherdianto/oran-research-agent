<h1 align="center">Installation Guide - Guideline</h1>

## Table of Contents

- [Table of Contents](#table-of-contents)
- [Project description](#project-description)
- [Access Method](#access-method)
- [System Architecture](#system-architecture)
  - [Software Requirements and Versions](#software-requirements-and-versions)
  - [Components Explanation](#components-explanation)
- [Repository Structure](#repository-structure)
  - [Configuration](#configuration)
  - [Installation Steps](#installation-steps)
- [Local Deployment](#local-deployment)
- [Cloud Deployment (Optional)](#cloud-deployment-optional)
- [Post-Installation Verification](#post-installation-verification)
- [Troubleshooting](#troubleshooting)
  - [Common Issues and Solutions](#common-issues-and-solutions)
- [Additional Resources](#additional-resources)

## Project description

**Project Name:** 6G/O-RAN Researcher Agent

**Description:** An AI-powered research assistant designed to accelerate literature reviews in the telecommunications domain. It leverages RAG (Retrieval-Augmented Generation) for local knowledge management and MCP (Model Context Protocol) for dynamic data ingestion from academic (ArXiv, OpenAlex) and industry (3GPP, O-RAN Alliance) sources.

**Key Features:**:

- **Intelligent Literature Synthesis:** Automates the extraction and summarization of technical information from complex telecom specifications and papers.
- **RAG-powered Knowledge Base:** Efficiently indexes and queries local documents (PDF, DOCX, MD) with multi-modal capabilities.
- **MCP Tool Integration:** Dynamically fetches and crawls new documents from external repositories using custom MCP tools.
- **Interactive Streamlit Dashboard:** Provides a user-friendly web interface for chatting with the researcher agent and managing documents.

**Target Users:** Telecommunication Researchers, 6G Engineers, Academic Students.

## Access Method

> [!NOTE]
> The application can be accessed locally or via a remote server if deployed.

```shell
# Local Access
streamlit run main/app.py
```

## System Architecture

### Software Requirements and Versions

| Component              | Implementation    | Version/Release    | Purpose                          |
| ---------------------- | ----------------- | ------------------ | -------------------------------- |
| Framework              | LlamaIndex        | Latest (v0.10+)    | RAG & Agentic Orchestration      |
| Web Backend            | Streamlit         | Latest             | UI Dashboard & File Management   |
| Local LLM Core         | Ollama            | v0.3.x             | Local Inference Engine           |
| Vector Database        | ChromaDB          | v0.4.x             | Persistent Embeddings Storage    |
| Embedding Model        | Nomic Embed Text  | v1.5               | Document representation          |
| Main LLM (Cloud-based) | Gemini 2.5 Flash  | Latest             | Reasoning & Synthesis            |
| Main LLM (Local-based) | Mistral Small 3.2 | Latest             | Reasoning & Synthesis            |
| Browser Driver         | Selenium          | v4.x               | Web Scraping for MCP Server      |
| Communication          | FastMCP           | Latest             | MCP Server Framework             |
| Data Processing        | PyMuPDF4LLM       | Latest             | PDF to Markdown Extraction       |
| OS Platform            | Ubuntu/Windows    | 22.04 LTS / Win 11 | Development & Execution Platform |

> [!NOTE]
> **O-RAN Version Naming Convention:**
>
> - **O-RAN Alliance Releases**: Named alphabetically (A, B, C, D, E, F, G, H, I, J, K, L, M...)
> - **O-RAN SC (Software Community)**: Follows Alliance releases with specific dates (e.g., L Release = 2024.06)
> - **OAI Releases**: Version numbers (v1.x, v2.x) with weekly tags (e.g., 2024.w40 = week 40 of 2024)
> - **Current Latest**: L Release (June 2024), M Release expected in December 2024

### Components Explanation

#### Agent Engine - ReAct Workflow

- **[agent_engine.py](../main/agent_engine.py)**: The core intelligence of the system. It implements a **ReAct (Reasoning + Acting)** agent using LlamaIndex. The agent follows a loop of Thought -> Action -> Observation to solve complex research queries. It is configured with a specialized telecom system prompt and has access to both the RAG tool (internal knowledge) and MCP tools (external fetching).

#### RAG Module - Multi-modal Knowledge Base

- **[rag/index.py](../main/rag/index.py)**: Handles the ingestion pipeline and vector store management. It uses `PyMuPDF4LLM` for high-fidelity markdown extraction from PDFs, preserving tables and image references.
- **[ChromaDB Vector Store](../main/rag/chroma_db/)**: A persistent local database that stores document embeddings. It enables semantic search through thousands of technical pages with sub-second latency.
- **[Image Extraction](../main/rag/extracted_images/)**: Automatically extracts and caches images/diagrams from technical specifications to provide visual context during literature synthesis.

#### Telecom MCP - Dynamic Crawler Server

- **[telecom_mcp/server.py](../main/telecom_mcp/server.py)**: A Model Context Protocol (MCP) server built with `FastMCP`. It exposes tools that allow the agent to perform real-time web operations.
- **ArXiv Tool**: Uses the official ArXiv API to find and download the latest academic papers based on semantic queries.
- **3GPP/O-RAN Crawler**: Implements `Selenium`-based automation to navigate complex standardization portals and download specific technical specifications (e.g., TS 38.300).
- **OpenAlex Integration**: Provides access to a massive open research graph for broader literature discovery across global publications.

#### Streamlit Dashboard - User Interface

- **[app.py](../main/app.py)**: A Streamlit-based web interface that provides a conversational AI experience. It handles session state, real-time tool execution logs (verbose mode), and document uploads for immediate RAG indexing.

## Repository Structure

```markdown
internship/
├── main/ # Core application logic
│ ├── app.py # Streamlit web interface entry point
│ ├── agent_engine.py # ReAct agent configuration and logic
│ ├── rag/ # RAG implementation (indexing, query tools, vector DB)
│ └── telecom_mcp/ # MCP Server and Client tools for crawling
├── docs/ # Project documentation and guides
├── data/ # Raw data sources (3GPP, ArXiv, O-RAN, etc.)
├── tests/ # Development tests and prototypes
├── .env # Environment variables (API keys, URLs)
├── README.md # Project overview
└── Weekly-Plan.md # Internship progress tracking
```

### Configuration

**Environment Variables:**
Create a `.env` file in the root directory with the following variables:

```bash
# LLM & Embedding Configuration
GEMINI_API_KEY=your_google_ai_api_key
OLLAMA_BASE_URL=http://<ollama-server-ip>:11434

# Optional Agent Settings
# SKIP_IMAGES=true  # Set to true to skip image processing in RAG
# REBUILD_INDEX=true # Set to true to re-index all documents on startup
```

### Installation Steps

1. **Clone the repository:**

   ```sh
   git clone <repository-url>
   cd internship
   ```

2. **Set up a Virtual Environment (Recommended):**

   ```sh
   python -m venv venv
   .\venv\Scripts\activate  # Windows
   # source venv/bin/activate # Linux/Mac
   ```

3. **Install dependencies:**

   Since the project uses various components, ensure the following core packages are installed:

   ```sh
   pip install streamlit nest_asyncio llama-index llama-index-llms-ollama llama-index-embeddings-ollama llama-index-vector-stores-chroma chromadb pymupdf4llm ollama docx2txt requests arxiv pyalex beautifulsoup4 selenium webdriver-manager fastmcp python-dotenv
   ```

4. **Install and Configure Ollama:**
   Ensure Ollama is installed and running either locally or on the remote server specified in `OLLAMA_BASE_URL`. Pull the required models:

   ```sh
   ollama pull llama3.1
   ollama pull mistral-small
   ollama pull nomic-embed-text
   ```

5. **Run the application:**

   ```sh
   streamlit run main/app.py
   ```

## Local Deployment

You can install and run the Ollama model and the agent locally on your machine. Follow the installation steps outlined above, ensuring that you have the necessary hardware (preferably with GPU support) to run LLMs efficiently.

### 1. Install Ollama

Download and install Ollama for your operating system:

- **Windows/macOS/Linux:** Visit [ollama.com](https://ollama.com) and follow the instructions for your platform.
- **Linux (Command Line):**
  ```sh
  curl -fsSL https://ollama.com/install.sh | sh
  ```

### 2. Pull Required Models

After installation, open your terminal (PowerShell on Windows or Terminal on Linux/Mac) and pull the models specified in the project configuration:

```sh
ollama pull mistral-small
ollama pull nomic-embed-text
```

### 3. Hardware Requirements & Model Selection

Select a model based on your system's available VRAM (GPU memory) or System RAM (if running on CPU).

| RAM/VRAM | Recommended Model | Parameter Size  | Performance |
| :------- | :---------------- | :-------------- | :---------- |
| 4 GB     | Phi-3 / TinyLlama | < 3B            | Fast        |
| 8 GB     | Mistral / Llama 3 | 7B - 8B         | Standard    |
| 16 GB    | Mistral Small     | 22B             | Recommended |
| 32 GB+   | Llama 3.1         | 70B (Quantized) | High-end    |

> [!TIP]
> This project is optimized for **Mistral Small** (for reasoning) and **Nomic Embed Text** (for RAG). Using a GPU with at least 12GB of VRAM is highly recommended for sub-second response times.

### 4. Configure Environment

Ensure your `.env` file points to your local Ollama instance:

```bash
OLLAMA_BASE_URL=http://localhost:11434
```

## Cloud Deployment (Optional)

You can deploy the Ollama model and the agent on Google Cloud Platform (GCP) to ensure high availability and leverage GPU acceleration. Based on the provided setup, here are the detailed steps for configuring the virtual machine and the Ollama service:

### 1. Create a Google Cloud Compute Engine Instance

Configure your VM with the following specifications to handle LLM workloads efficiently:

![picture 1](https://i.imgur.com/8sO3eDB.png)

**Machine Configuration:** Use a GPU-optimized machine type. In this example, the `g2-standard-8` (8 vCPUs, 32 GB RAM) is chosen, which is part of the G2 series powered by NVIDIA L4 GPUs. Set the provisioning model to **Spot** for significant cost savings if your workload allows for interruptions.

![picture 0](https://i.imgur.com/P8WBWuH.png)

**GPU Setup:** Ensure the **NVIDIA L4** GPU is selected. This provides the necessary hardware acceleration for running Llama 3.1 or Mistral models through Ollama. Choose a region like `asia-southeast1 (Singapore)` depending on your proximity.

![picture 2](https://i.imgur.com/uRnq3pI.png)

**Boot Disk:** Select **Ubuntu 22.04 LTS Minimal** as the operating system for a lightweight environment. A **Balanced persistent disk** of at least **30 GB** is recommended to store OS files and several LLM models.

### 2. Configure Firewall Rules

To allow the Streamlit app or other clients to communicate with the remote Ollama server, you must open the default Ollama port.

![picture 5](https://i.imgur.com/YQMltFW.png)

**Allow Ingress:** Create a new firewall rule (e.g., `allow-ollama`) with the following settings:

- **Targets:** Apply to all instances (or specific tags).
- **Source Filter:** IP ranges (e.g., `0.0.0.0/0` for public access, though specific IPs are safer).
- **Protocols and ports:** `tcp:11434`.

### 3. Install Drivers and Ollama Service

Once the VM is running, SSH into it and perform the following steps as seen in the command history:

![picture 6](https://i.imgur.com/uVNlQjU.png)

**System Setup:**

- Update local packages and install monitoring tools: `sudo apt update && sudo apt install pciutils lshw -y`.
- Install NVIDIA drivers: `sudo apt install ubuntu-drivers-common -y` followed by `sudo ubuntu-drivers autoinstall`.
- Install Ollama: `curl -fsSL https://ollama.com/install.sh | sh`.
- Verify GPU detection: `nvidia-smi`.
- Pull models: `ollama pull mistral-small`.

### 4. Enable External Access for Ollama

By default, Ollama only listens on `localhost`. To allow external connections, you must modify the systemd service.

![picture 3](https://i.imgur.com/rFZBNfx.png)

**Systemd Override:** Create a service override to set the `OLLAMA_HOST` environment variable:

1. Run `sudo systemctl edit ollama.service`.
2. Enter the following configuration:
   ```ini
   [Service]
   Environment="OLLAMA_HOST=0.0.0.0"
   ```
3. Restart the service: `sudo systemctl restart ollama`.

### 5. Final Verification

![picture 4](https://i.imgur.com/OUWgDBZ.png)

Test the connection from your local machine (or the Streamlit host) using PowerShell or Terminal:

```powershell
curl http://<YOUR_VM_IP>:11434/api/tags
```

If you see a JSON response with your pulled models, the cloud deployment is complete!

## Post-Installation Verification

Follow these steps to verify your installation was successful:

1. **Check Streamlit Application:**
   Run the application and check if the dashboard appears at `http://localhost:8501`.

2. **Verify Agent Initialization:**
   In the Streamlit sidebar, check if the "Initializing Agent and Tools..." spinner completes successfully. If it fails, check the terminal for errors related to Ollama or MCP.

3. **Test Connectivity:**
   ```bash
   # Verify Ollama is reachable
   curl http://localhost:11434/api/tags
   ```

## Troubleshooting

### Common Issues and Solutions

1. **Issue: MCP Server fails to start**
   **Error:** `FileNotFoundError: MCP server script not found at ...`
   **Solution:** Ensure you are running `streamlit run main/app.py` from the project root directory.

2. **Issue: Ollama Connection Refused**
   **Error:** `ConnectionError: HTTPConnectionPool...`
   **Solution:** Verify that the `OLLAMA_BASE_URL` in your `.env` is correct and that the Ollama service is running. If using a remote server, ensure the port 11434 is open.

3. **Issue: Missing NLTK/LlamaIndex Data**
   **Solution:** Some components might require downloading additional resources on the first run. Ensure you have an active internet connection.

4. **Issue: Resource Exhaustion (Memory)**
   **Solution:** If the system is slow or crashes during ingestion, enable "Fast Ingestion" in the sidebar to skip image processing.

## Additional Resources

**Internal Documentation:**:

- [Project Overview](../README.md)
- [Architecture Design](05_Architecture-Design.md)
- [User Guide](12_User-Guide.md)
- [Agent Logic](09_Agent-Logic.md)

**External Tools:**

- [Streamlit Documentation](https://docs.streamlit.io)
- [LlamaIndex Documentation](https://docs.llamaindex.ai)
- [Ollama Model Library](https://ollama.com/library)
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io)

**Contact:**

- **Maintainer:** Bryan Herdianto (<you@example.com>)
- **Laboratory:** Broadband Multimedia Wireless Laboratory (BMW Lab)
