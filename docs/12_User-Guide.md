<h1 align="center">User Guide - Guideline</h1>

## Table of Contents

- [Project description](#project-description)
- [Access Method](#access-method)
- [Execution Status](#execution-status)
- [Repository Structure](#repository-structure)
- [User Operations](#user-operations)
  - [Starting the Agent](#1-starting-the-agent)
  - [Knowledge Management](#2-knowledge-management)
  - [Interacting with the Agent](#3-interacting-with-the-agent)
  - [Reading Agent Outputs](#4-reading-agent-outputs)
  - [Database Management](#5-database-management)
- [Troubleshooting](#troubleshooting)
- [Additional Resources](#additional-resources)

## Project description

**Project Name:** 6G/O-RAN Researcher Agent

**Description:** An AI-powered research assistant designed to accelerate literature reviews in the telecommunications domain. The system allows users to interact with a knowledge base of local documents and dynamically fetch new research papers or technical specifications via a conversational interface.

**Key Features:**:

- **Conversational Research:** Chat with an agent that understands 3GPP, O-RAN, and academic telecom literature.
- **Dynamic Data Ingestion:** Use MCP tools to fetch papers from ArXiv or specifications from standardization portals directly from the chat.
- **Context-Aware RAG:** Query uploaded documents with high precision, including support for tables and diagram extraction.

**Target Users:** Researchers, Engineers, and Students working in 6G and O-RAN.

## Access Method

> [!NOTE]
> The application is hosted as a Streamlit web service.

```shell
# Navigate to project root
cd internship

# Run the Streamlit application
streamlit run main/app.py
```

> [!TIP]
> Once running, the interface will be accessible at `http://localhost:8501` by default.

## Execution Status

| Step                                         | Status | Execution Status / Notes                          |
| -------------------------------------------- | ------ | ------------------------------------------------- |
| RAG Core Pipeline (Indexing & Search)        | ✅     | Implemented using LlamaIndex and ChromaDB         |
| MCP Telecom Crawler Server                   | ✅     | Tools for ArXiv, 3GPP, and OpenAlex implemented   |
| Agent Engine (ReAct Workflow)                | ✅     | Reasoning logic and tool orchestration verified   |
| Streamlit Dashboard Development              | ✅     | Interactive frontend with file management         |
| Image & Metadata Extraction Refinement       | ✅     | Finished optimizing image caching and PDF parsing |
| Comprehensive User & Developer Documentation | ✅     | Finished                                          |

## Repository Structure

```markdown
internship/
├── main/ # Core Logic
│ ├── app.py # User Interface (Streamlit)
│ ├── agent_engine.py # AI Agent Configuration
│ ├── rag/ # Document Indexing & Search
│ └── telecom_mcp/ # Web Data Fetching Tools
├── data/ # Global Data Source Storage
├── docs/ # User and System Documentation
└── tests/ # Prototype and Debug Scripts
```

## User Operations

### 1. Starting the Agent

To start your session, run the Streamlit app and wait for the "Initializing Agent" spinner to finish. This loads the LLM and the MCP tools.

### 2. Knowledge Management

- **File Upload:** Use the sidebar to upload PDF, DOCX, or Markdown files. They will be automatically indexed into the RAG system.
- **Fast Ingestion:** Toggle this on if you are uploading large documents and don't need image/diagram extraction. This significantly speeds up the initial indexing.
- **Image & Metadata Gallery:** Access the "Extracted Assets" tab to view diagrams, tables, and bibliographic metadata extracted from technical specifications.
- **Rebuild Index:** Use the "Rebuild Knowledge Base" button if you've added many files manually to the `data/` folder and want to refresh the index.

### 3. Interacting with the Agent

The agent understands natural language. You can ask:

- **Direct Queries:** "What are the key changes in 3GPP Release 18 for NR?"
- **Tool-Triggered Queries:** "Fetch the latest papers on O-RAN RIC security from ArXiv."
- **Comparative Synthesis:** "Compare the handover mechanisms in TS 38.300 vs ORAN-WG2 specifications."

### 4. Reading Agent Outputs

- **Thoughts:** The agent will display its internal "thought" process, showing you why it chose a specific tool.
- **Tool Outputs:** You will see logs when the agent downloads a paper or queries the database.
- **Citations:** The agent will strive to cite the filename or source of the information provided.

### 5. Database Management

- **Clear Index:** Use the "Reset Vector DB" option (admin mode) to delete all indexed data and start fresh.
- **Collection Switching:** If you have multiple research projects, you can switch between different ChromaDB collections in the sidebar.

## Troubleshooting

### Common Issues and Solutions

1. **Issue: Agent is slow to respond**
   **Solution:** Check if you are running a local LLM via Ollama. Larger models (e.g., Llama 3 70B) require significant GPU resources. Switch to a smaller model (8B) or ensure the connection to the Gemini API is stable.

2. **Issue: MCP tools not fetching results**
   **Solution:** Ensure you have an active internet connection. For standardization portals (3GPP), the crawler might be blocked by a CAPTCHA or temporary IP ban. Try a more specific search query.

3. **Issue: Uploaded PDF not showing in chat**
   **Solution:** After uploading, the agent needs to index the file. If it doesn't appear, try clicking "Rebuild Knowledge Base" in the sidebar to force a refresh.

4. **Issue: Streamlit "Running" state hangs**
   **Solution:** This typically happens during large indexing tasks. Check the terminal/console for progress logs. If it hangs for more than 5 minutes, restart the app.

## Additional Resources

- **Main Repository:** [GitHub](https://github.com/your-username/your-repo)
- **Detailed Docs:** [Project Documentation](10_Project-Documentation.md)
- **Setup Guide:** [Installation Guide](11_Installation-Guide.md)
- **Framework:** [LlamaIndex Documentation](https://docs.llamaindex.ai/)
