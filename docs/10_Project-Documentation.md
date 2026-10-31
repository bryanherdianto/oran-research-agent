<h1 align="center">Project Documentation - Guideline</h1>

## Table of Contents

- [Table of Contents](#table-of-contents)
- [Introduction](#introduction)
- [Execution Status](#execution-status)
- [Minimum Requirements](#minimum-requirements)
- [System Architecture](#system-architecture)
  - [Software Requirements and Versions](#software-requirements-and-versions)
  - [Components Explanation](#components-explanation)
    - [Agent Engine - ReAct Workflow](#agent-engine---react-workflow)
    - [RAG Module - Multi-modal Knowledge Base](#rag-module---multi-modal-knowledge-base)
    - [Telecom MCP - Dynamic Crawler Server](#telecom-mcp---dynamic-crawler-server)
    - [Streamlit Dashboard - User Interface](#streamlit-dashboard---user-interface)
- [Use Case Diagram](#use-case-diagram)
- [Message Sequence Chart (MSC)](#message-sequence-chart-msc)
  - [UC1: Search \& Fetch External Papers](#uc1-search--fetch-external-papers)
  - [UC2: Query Agentic Knowledge Base](#uc2-query-agentic-knowledge-base)
  - [UC3: Ingest \& Index Local Documents](#uc3-ingest--index-local-documents)
  - [UC4: Generate Comparative Literature Summaries](#uc4-generate-comparative-literature-summaries)
  - [UC5: Extract \& View Metadata/Images](#uc5-extract--view-metadataimages)
  - [UC6: Manage Vector Store Indices](#uc6-manage-vector-store-indices)
- [Flowchart](#flowchart)
  - [UC1: Search \& Fetch External Papers](#uc1-search--fetch-external-papers-1)
  - [UC2: Query Agentic Knowledge Base](#uc2-query-agentic-knowledge-base-1)
  - [UC3: Ingest \& Index Local Documents](#uc3-ingest--index-local-documents-1)
  - [UC4: Generate Comparative Literature Summaries](#uc4-generate-comparative-literature-summaries-1)
  - [UC5: Extract \& View Metadata/Images](#uc5-extract--view-metadataimages-1)
  - [UC6: Manage Vector Store Indices](#uc6-manage-vector-store-indices-1)
- [Class Diagram](#class-diagram)
- [System Parameters](#system-parameters)
- [Deployment Architecture](#deployment-architecture)
- [References](#references)

## Introduction

This document presents the **6G/O-RAN Researcher Agent**, an AI-powered system designed to automate and accelerate the literature review process for telecommunications research. By combining Agentic RAG (Retrieval-Augmented Generation) with the Model Context Protocol (MCP), the system provides a unified interface for querying local knowledge and fetching real-time technical specifications and academic papers.

1. **Background**:
   - The rapid evolution of 6G and O-RAN standards creates a massive volume of technical documentation (3GPP, O-RAN Alliance) and academic research.
   - Traditional literature review is manual, time-consuming, and prone to missing critical updates in highly technical domain-specific data.

2. **Importance**:
   - Accelerates research cycles by providing instant synthesis of complex technical specifications.
   - Ensures researchers have access to the latest papers and specs through automated crawling and indexing.
   - Reduces the cognitive load of navigating decentralized documentation repositories.

3. **Contribution**:
   - **Agentic RAG System**: Implements a ReAct (Reasoning and Acting) agent capable of deciding whether to query internal knowledge or fetch external data.
   - **MCP-based Crawler**: A modular Model Context Protocol server that enables the agent to search and download papers from ArXiv, 3GPP, and OpenAlex.
   - **Multi-modal Documentation Processing**: Support for PDF, DOCX, and Markdown with specialized extraction for technical diagrams and tables.

4. **Challenges**:
   - **Technical Domain Accuracy**: Ensuring the LLM correctly interprets specialized telecom acronyms and complex network formulas.
   - **Data Heterogeneity**: Managing diverse document formats and structures from different standards bodies.

## Execution Status

> [!NOTE]
> **Status Icons:**
>
> - ✅ Completed successfully
> - ⏳ In progress
> - ❌ Error

| Step                                         | Status | Execution Status / Notes                          |
| -------------------------------------------- | ------ | ------------------------------------------------- |
| RAG Core Pipeline (Indexing & Search)        | ✅     | Implemented using LlamaIndex and ChromaDB         |
| MCP Telecom Crawler Server                   | ✅     | Tools for ArXiv, 3GPP, and OpenAlex implemented   |
| Agent Engine (ReAct Workflow)                | ✅     | Reasoning logic and tool orchestration verified   |
| Streamlit Dashboard Development              | ✅     | Interactive frontend with file management         |
| Image & Metadata Extraction Refinement       | ✅     | Finished optimizing image caching and PDF parsing |
| Comprehensive User & Developer Documentation | ✅     | Finished                                          |

## Minimum Requirements

| Component    | Requirement                                                         |
| ------------ | ------------------------------------------------------------------- |
| CPU          | 4-core processor (Intel i5/AMD Ryzen 5 or better)                   |
| GPU          | Optional (NVIDIA RTX series recommended for local LLM acceleration) |
| Memory (RAM) | 16 GB RAM (minimum for running 7B-8B local models)                  |
| Storage      | 50 GB available disk space (for model weights and vector DB)        |
| Network      | Broadband connection (for MCP crawling and Gemini API)              |
| GCE          | For VM with higher RAM to run model with higher parameters          |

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

## Use Case Diagram

> [!NOTE]
> **Guideline:** Define the system features and use cases that fulfill project requirements. Use Mermaid diagrams to illustrate actors, use cases, and their relationships. Each use case will be detailed in the MSC section.
>
> **Required Content:**
>
> 1. **Use Case Diagram**: Mermaid diagram showing actors and their interactions with the system
> 2. **Actor Definitions**: Identify all external entities (users, systems, components)
> 3. **Use Case Definitions**: List all functional capabilities with clear names
> 4. **Relationships**: Show interactions between actors and use cases

**Implementation:**

![Use Case Diagram](https://i.imgur.com/Lm8QA3x.png)

### 1. Actor Definitions

| Actor                | Type      | Description                                                                                                                       |
| :------------------- | :-------- | :-------------------------------------------------------------------------------------------------------------------------------- |
| **Researcher/User**  | Primary   | The human user who interacts with the system via the Streamlit dashboard to perform literature reviews.                           |
| **External Systems** | Secondary | External web-based repositories and APIs (3GPP FTP, ArXiv, OpenAlex) that the system interacts with to fetch technical documents. |

### 2. Use Case Definitions

| ID      | Use Case Name                      | Description                                                                                                        |
| :------ | :--------------------------------- | :----------------------------------------------------------------------------------------------------------------- |
| **UC1** | **Search & Fetch External Papers** | The user requests research papers, and the system connects to external APIs to find and download them.             |
| **UC2** | **Query Agentic Knowledge Base**   | The researcher asks technical questions, and the agent retrieves context from the local vector database to answer. |
| **UC3** | **Ingest & Index Local Documents** | The user uploads local files, which the system processes and stores in its internal vector index.                  |
| **UC4** | **Generate Literature Summaries**  | The system synthesizes information from multiple retrieved or indexed documents into a structured summary.         |
| **UC5** | **Extract & View Metadata/Images** | The system extracts figures, tables, and bibliographic metadata for the user to review.                            |
| **UC6** | **Manage Vector Store Indices**    | The user performs maintenance on the internal index, such as clearing specific collections or updating entries.    |

### 3. Relationships

- **Initiator**: The **Researcher** (Primary Actor) initiates every functional use case through the system's dashboard.
- **Support Interaction**: **UC1** specifically interacts with **External Data Sources** (Secondary Actor) to fulfill requests for external literature.
- **Internal Processing**: Use cases UC2 through UC6 are handled internally by the system's logic and data layers (LLM, Embedding, and ChromaDB), which are not considered actors as they are part of the system itself.

## Message Sequence Chart (MSC)

> [!NOTE]
> **Guideline:** Illustrate component interactions for each use case using sequence diagrams. Focus on message flow across system interfaces (O1, A1, E2, F1 for O-RAN). MSC shows **component communication**, while flowcharts show **algorithm logic**.
>
> **Required Content:**
>
> 1. **Sequence Diagrams**: Mermaid diagrams showing message exchanges between components
> 2. **Interface Labels**: Include interface names (O1, A1, E2, F1, eCPRI, Uu)
> 3. **Message Content**: Document message parameters and data structures
> 4. **Timing**: Show order of operations and dependencies
> 5. **Error Scenarios**: Include alternative flows and error handling where relevant

**Implementation:**

### UC1: Search & Fetch External Papers

This MSC illustrates how the Agent uses the Model Context Protocol (MCP) to fetch real-time papers from external APIs like ArXiv or 3GPP FTP.

![MSC UC1](https://mermaid.ink/img/pako:eNptU2FP2zAQ_Ssnf5g6rQTatA2JJqSqBdaNQtcWCU2VJpMcrUUSh7NTKIj_vnPSMraSD4mtvHv33j37RcQ6QREJgw8l5jEOlVySzBY58FNIsipWhcwtXBskkAamaFBSvEL6ADNyiJkllFmqLAylWd1qSck-tL9EfjO6XpzmS5UjNKbYj-3nffh4MHHgOaYY66zazpDWH4k4fap4-YOUyxT6k5GBRp9u1PrQP59MmL0uco4OTk6uRxG3ZzD8wM2jpsREsBBXB9P-JUxHA-izWWUxtiXhQmxLR1xYKY9YR57AzxJpA3Np7mtA9e8vZr7S5XLFixHkiAkQxs51IQsk8_WWDk_uiG1VIsFqkLl5ZEF2pYy3k7ujZO9MqHUKA5mmEdRx_Jb0pNaNB6djOz8GMpznELkZcHD801hofJvPJ3B-Ot_CGHCwo70ZXxx-n11dupQLnRtOZIxWJtJK-AKT4RlcqPzevGvwzqOTdFXaouTNheJO-o6NpriWb1b_97I_nkeVpmDKLJOknrEajV0hz6QAn9lMmdr9kbgI61MHA81ROs6FONMlJ-NvW3ue9096Lv0IhsoUqdxwiG6IzrZrAJ9gVktAI5piSSoR0Z1MDTZFhpRJtxcvjm0hWF7GB8N1TCTduyavXMRn8ZfWmYgslVxGzuEbSVnwSHd37Q3CBwlpwKqtiNpBq-IQ0Yt4ElHQ9vxe2A46x52jbqfr-02xEVGr43vH3VYYto7CTuu4F7w2xXPV9MgLwl67HfRCv9sNAj_kAkyU1TSu73t17V__AHpISbU?type=png)

### UC2: Query Agentic Knowledge Base

This MSC shows the internal RAG flow when the researcher asks a question based on already indexed documents (local storage).

![MSC UC2](https://mermaid.ink/img/pako:eNptU2tv2jAU_StX_jAxlTIgQEg0daLQVUhF64B20oRUmeSSWCR2ajsrtOK_7zo8WrXlQ7hxzjn3ca5fWKRiZCEz-FiijHAkeKJ5vpBAv4JrKyJRcGnhzqAGbmCKBrmOUtSfYMYOMbMaeZ4JCyNu0qXiOv4IHSRIT0LvgyuZCIlQm-Igsl8_wqeD6yo5_U1UXGYEHcsYN59AR5cOOUy1yjnFtXuMrNJUldJI8D3BdXN-cXE3DmFg1iEs2J-UUz0awaYIV20Q0qJe8YgOtEgS1ObHgh3IY6JWdYcwK5c5dfq7RL3df60-vALmqSqTlIIxGAqzGGh20Rry7fel_nZRpZE8g7VUTxnGCcKSG4SV0MY2juUeNal_UlQqgyHPshAeXdqHE_XBUWvV4WEwRCDa6JIKxZymIyIKnH2vcxG5yLgW9kgZXZ6_ZirO1-R4hv_cZIdpKdcGahO0POaWwxnMcWPfpHrTtivyV2mLkl6GirrcWFiRJ-Bd397CfAZev-E1m-87PNCnyI2S8AVmW0mGGPGMMJDmCXU1tdIImZxkz-DmZvJeyFk7EqbI-BZ-Kp1zazE-aLyx0S1CCPcCn6iXKJUiIi9oxwslDbI6S7SIWbjimcE6y5F03Dt7cRILRqXluGBuf2Ku125BdkSiPfyrVM5Cq0uiabcBJ5GyoNkd79npVCOtsx6qUloWtv1uJcLCF7Zhod9ueL2g7Xf6nWa30_W8OtuysNXxGv1uKwhazaDT6vf8XZ09V1mbDT_otdt-L_C6Xd_3gladYSzI7cn-sld3fvcfgIJKjg?type=png)

### UC3: Ingest & Index Local Documents

This MSC shows the data ingestion pipeline when a user uploads a new technical specification.

![MSC UC3](https://mermaid.ink/img/pako:eNptk1uP2jAQhf-K5YeKVQFxD_HDSkC2q0jLFnFppSovQzwEaxM79UWFIv57HcKiXdG8xI6_OXN8HJ9oqjhSRg3-dihTjARkGopEEv-UoK1IRQnSko1BTcCQJRoEne5R_4eJK2JlNUKRC0siMPutAs3v0eXk-aLmX3PFXY6kEcsMjX24Zxegr80Xx7lbRN8GLy_zeyyaVshsr1UBftz4galV2ttRGr1qXVBto_X4uIkZ2ZS5Ak4S-r21nLy2ViWm7ZLvEnolY895f4ystcgyb6A2KNRVyq95ojbHyNPBakgtWePBki9kDdscTQ3WSOtdbpYjSDIH_cbVH0lmSlqUNvmkWoPVysE6yP2unHwTMrtjnlGiBovkqdgi5x4xpPGMhZCCTBbxw2fZaMrqPEgdjiFfyVKkezJHCxws1HA0vZn9qYUXX7k0RWM-it1C5FX3WHI8eGmwznyIb3OJJhKmzOHok45U6gq_2ZpH_i68c3l-TCht0kwLTtkOcoNNWqAuoJrTUyWaULvHAhPK_JD7_KqjOvsif_y_lCoos9r5Mq1ctr-JuIvD6399-6rRO9Az5aSlrBeEFxHKTvRAWdBr90dhLxiMB53hYNjvN-mRsu6g3x4Pu2HY7YSD7ngUnJv076Vrpx2Eo14vGIX94TAI-qEvQC58vvP6cl3u2PkfIBgW1w?type=png)

### UC4: Generate Comparative Literature Summaries

This MSC shows how the system synthesizes information from multiple retrieved sources to create a technical comparison.

![MSC UC4](https://mermaid.ink/img/pako:eNqNVF1v2jAU_StXfpg6iTIgQIgfKjG6MaTSTdBu0sSLSW6JtcTObKeUVvz3XSd8jfaheYid5Nxzz_Fx_MJinSDjzOLfElWM11KsjMgXCugqhHEyloVQDu4tGhAWZmhRmDhF8wZm4hFzZ1DkmXRwLWy61MIkr6HDFdKd0PXki1pJhXAxw2HsPr6Gz4bjqjkNU52UWQV1RuIjmjfgNzdTD_fDxRhzqeSnqbTOiIzANdz7uby6up9wskTereOwYCOdEw9CKlSiiRukgrs5BINm0GrBo4Xvs-Ht5a9xZ8F2NBMiqTxwmJfLnFzXHNJqtWeuoRXqiL5LdblKaTIBhZiAVbIo0Fl4MDqHpXYp2AJj29wr3tfTInD4ii5OT2q0Oeqs4QS7PHb7tjc00srhEwXwPtKD3_dwfj6Xem71Vq_J7lpmGdiNcila-YwgwIllhs3_ayk8Dj9oLYoqmfkRHx8X2Es8OIIPpGCXC1WfKJ0K8yfRa8rSNyLcvMxzYTYwVCLbWGnPhfttUe_jXZzCyUekPAtt3Enyfhdx-ClxfRp71YU12MrIhPEHkVlssBxNLvwze_EEC0Z2clwwby4hfV75lopoA__WOmfcmZLKjF-6A0lZJMLtf9LDW4MqQTPSpXKMdwZBRcL4C3tiPOw0g37UCbuDbqvX7QX0ccN4uxs0B712FLVbUbc96IfbBnuuuraaYdTvdMJ-FPR6YRhEVICJdNpM65OiOjC2_wDDyFxp?type=png)

### UC5: Extract & View Metadata/Images

This MSC demonstrates how the system retrieves supplementary visual data and metadata for specific documents.

![MSC UC5](https://mermaid.ink/img/pako:eNptU11v2jAU_SuWH6ZNCgwIEJKHSh1MVSbRTmWtqikvbnxJLBKbXTtbO8R_33USoFKXFytX58vH9oHnRgJPuIVfDegcVkoUKOpMM_r2Ap3K1V5oxx4sIBOW3YMFgXkJ-B9M6hEbhyDqSjm2ErZ8NgLle-j99U2rRsvayKYC9vHri0ORO4Of3sOXghw9Ia1FAZ_X4IQUTnTzTHcEH3FwdfWQJmxZqXyXsIw_KvjTkeyFtTXIViZvaiDpp4z39JTIFCihPVIZ1l0w19aCsycfwhCytSanEvJdq7hHGEC3B5CUtaN4QgsdXNRdg5rlfiiZarOxD-zb5u6W1X3Ek9WtccDMb6qeqEFvmW6ZNq4XCJhDVRSE-C7Qn1EfQRn9Nm_fywa07OoguCu97_pseS7BF-lzakl6N6KqAF-ZIOYX9fwDnliqt4YHvEAlebIVlYWA14C18P_84JUy7kqoIeP-EKTAnW_5SCQ6zp_G1Dxx2BANTVOUZ5FmT0lOd_A8xTbI0jTa8WSyiFoRnhz4C0-iyTCcx5NoupiOZtNZGAb8lSfjaThczMZxPB7F0_FiHh0D_rd1HQ2jeD6ZRPM4nM2iKIzHAQep6Natu4fQvofjP7q9_6I?type=png)

### UC6: Manage Vector Store Indices

This MSC shows the administration flow for maintaining the vector database.

![MSC UC6](https://mermaid.ink/img/pako:eNptUtFum0AQ_JXTPrWSQw0YY-4hkg1SZalWpSTuQ8XLltsACtzR41DiWv73LuBEkRJe4GBmdmbYMxRGEUjo6e9AuqCsxtJim2vBV4fW1UXdoXbi2JMV2Is76gltUZH9BLMfEffOErZN7USGffXHoFUfoXfb75Ma3w6osfxMLtuNkLSypkV-_vKLCmcs6xtLX3M9E0ZfN7e3x70U28LVRkuRQ9qwR5EO1hLr7LWilxyu-D2jeawUD7Yuee6UyImfHVkc-a_CjGFktpMio4YcidQ0DU0jxLcrKdvN2Gx386q6LZ60eW5IlTQTP0hOsNnhD1NgIw7kUKFDkSL3-h58DXbs-DOJ-1PvqOX8fHgXZmyATdZ91-CJw09x5wGkPHaK6iQeuThNz0KZYmi5lN7LARZQ2lqBfMSmpwW0ZFscz3Ae5XNwFbWUw9ioQvs0VnhhEv-c38a0IJ0dmGbNUFZvIsPk9bpGb2_5PyiyqRm0Axkk_iQC8gwvIOPAC9dJEK82q2W0isJwASeQ_ir0NpGfJP4yWfmbdXxZwL9p6tKLk3UQxOskjKI4DhMmkKp5Kw7zLk8rffkPsV7ohw?type=png)

## Flowchart

> [!NOTE]
> **Guideline:** Define the logic and decision-making algorithms for each use case. Flowcharts illustrate **algorithm logic** (conditional branches, loops, decision criteria), while MSC shows **component interactions**.
>
> **Required Content:**
>
> 1. **Decision Points**: Show conditional branches using diamond shapes
> 2. **Logic Flow**: Include if/else logic and loops with clear conditions
> 3. **Threshold Values**: Document criteria and parameters for decisions
> 4. **Error Handling**: Show alternative paths for failure scenarios
> 5. **Clear Styling**: Use consistent colors and ensure text readability

**Implementation:**

### UC1: Search & Fetch External Papers

![Flowchart UC1](https://mermaid.ink/img/pako:eNp1VGFvmzAQ_SuW96XTaBugIQVNnaJkzSK1K2pSaRvpB88cCSrgzDZtaZr_PmMDpVXLB7Dv3t3zvWexw5TFgAOcZOyBbgiXaDldFUg9C6l2B5H-BGgBhNMNuoZ_JQh5-9lg5sW2lNGNAI6gkMAFuoPqgfFYHE-v5rcGNNkAvRuvFWCn34jWgeDrX358NhdINeQVSuvygmTf9qui7W0i0ZKn67ViuJk4puiCUZKh6_GsIfj-2CDnsWqfJlUXQQtWcgq6asx_pfcWcmdhaKGrLRTjDB5vW7ZmsOhyEqpZ-b3iUySZqQzn3eAGHRIuINJvZLJiywphiBQ5J1SiHCSJiSToCwqn56KjmrKHImMk3rULXaUg9ew1YAZS7aJzkEpxtUITprQopMbdpwT9WC7D4_Nl2JxmUeY54ekTRDMogBMJTajqKrTwKUUXF5dN0TQV24xUB1GzqGcoMymQZKg2tLa4dxHQ4eGZsbvnvA6-2PvW7jr9_JM9d3a8C_gN4rkzu-XsDKwZGu1fGaUT2oCeIzrYqvpa7Bcqo-472fqknZR9J3TbN5luaziNhu3phawyaHRL0iwLPoGbOElsUZYxHnwaDAZ9YE8Qg04SGsfOB-hWqg6b-PTkA2zrrYHSU_Co34NiC695GuMgIZkAC-fAc1Lv8a7ussJyAzmscKCWMeF3K7wq9qpoS4o_jOU4kLxUZZyV603XpNyqSw_TlKw5ybsohyIGPmFlIXHg2p5ugoMdfsSB4_hHruc7J7btDdyhbVu4woE98I9Oh7Y_coe-Y3uOO9xb-EnTDo5Gvuc4I893h8PRyPVdC0OcSsYvzd9M_9T2_wEQ1ZQj?type=png)

### UC2: Query Agentic Knowledge Base

![Flowchart UC2](https://mermaid.ink/img/pako:eNp1U2tv2jAU_SuWK02dlLI8GmiiqRODdZoE0wZs0hb6wXVuEquJjWwHSIH_PucBA1XlS7jxOeeee268w1TEgEOc5GJDMyI1WoyXHJnfXJvqOmoeIfpZgqzQN74q9eP7FjBMgetFJso001FToCEnefUCqoV_fJIf7segQRaMm5dUcA1bjThADPFjqzIDLRmsIZpDQbhmFM2BSJo15FEmRUHGn9FvoFrIWlZpQ2ypDyw32rsZ5LA2VDRq9Rvmgyh5_OlwgtZlNBLFk3FyMkKzkj-rBr9hOkPzSmko0A_TdKU7f1OmFONptJAsTUGiXyMnbBhftqa5mbfze3L1FThIoiGaTKZGkesMFGubzIAowY0aWjNiJh9SfUpBrQRXcB2NmVrlpDJRqo1p9w5NmPFYZ362FnRzc3-R_-uNNJBjuJdRN0dteJdR1gf7P6D2bV6vjr6L_TGPi2AbwePclyl0NtrpjiSlqxy6SRKW5-EVeImbxBYVuZDhlW3b58DOQYtMEhrH7hvIztwJmgT09g3o0VOHpXfQp8EZFls4lSzGYUJyBRYuzFdM6hrvapklNnstYIlD8zcm8nmJl_xgSCvC_wpR4FDL0tBkvYyTSLmKTSZjRlJJ_kOAxyBHJkiNQ8-1Gw0c7vAWh64b9Lx-4N46Tt_2fMexcIVDxw56d74TDDw_cJ2-6_kHC780Xe3eIOi77qAfeL4_GHiBZ2GImbk80_aiN_f98A_Z2E40?type=png)

### UC3: Ingest & Index Local Documents

![Flowchart UC3](https://mermaid.ink/img/pako:eNpVU11vmzAU_SuW-9JJNOUjkIKmPiy0XaWwVU06TSN5cPBNYhXsyJguLMp_r7GTjPBg7Ms599x7Lt7jQlDACV6V4m-xIVKhWTrnSD9TpU_XuXkl6JGVgN62pSB08cUCfpGSUaIgP20saNZu4etS3t6_pI8OSn-OfzsoSxeW80JkDXm3Mr5GY8EVcGXRbdZoxnAyyTTWoiekFY3KH3ZKkkLpimRTqEZCbRgzsiyhdtB3IBSk3jxXZA2yPUqNNw1_1yr5KxSN1vsAHSJdIpCGP92WTCmNOOs9VEug-RNwkF075kg1wOr9EBUrbp-gYpyhTNtWLk5OCQm5WRHjWkWKiqTfDOlta5zJQBG9IeiZU9idBadNUUBdX-dHWErqzVIQSTv3FXRO94aBbm7uz65fzsB8Mub2fDZB62HfTxM-uXPplflk2u4ZYoKmu167NmjLPxVZq1bP35a6YmWZXEGw8lfUKUQpZHLluu4F0LKP0OIOoiLuQbGD15JRnKxIWYODK5AV6c5432WZY7WBCuY40VtK5Pscz_lBk7aE_xGiwon-WzRNima9OSdpjM8pI2tJ_kNAD0WORcMVTgJ_aHLgZI93OPH9eBBEsT_0vMgNQs9zcIsTz40Hd6EXj4Iw9r3ID8KDg_8ZVXcwiiPfH0VxEIajURAHDgbKtGeZvWnmwh0-ATOTHoY?type=png)

### UC4: Generate Comparative Literature Summaries

![Flowchart UC4](https://mermaid.ink/img/pako:eNptU02P2jAU_CuW97KVAs3HJpCoWqmCqpflwtIeGvbgdV7AwrFT29mSBf577STQtGou8bNn5s0b2SdMZQE4wyWXv-ieKIM2y61A9ns2trrPu1-GFrKqiWJaCrSGnw1o8_JhwAEHavJvGhTS3VqjquGG1Rw-vaqPj0wUcIQCFZI2FQijX3ril6NRxDLXYBSDN0AHaK0CNUwK3TFLqRC9Nba0oWMrzB40e4fTQgoDR4Nc0VHeCGcFcRKXK_zpaZV_BQGKGEAr52yia6Douakqotqexgj6vLPmkB7Ery7XUDIBeX_YF26IjmW7W6ABQVtE90APN4tLKeA-XzJdc9KOw9uQVw4uulHIaDJ5HGIcR9ptDyH9lViPv4Xwbyju-Pzd5XB2s__3eCMl4kTt4DzMNB62078x7aLbcCNdbWvTchjMl4zz7A6iMiwLj0ouVXbn-_4Y6KgDjs4hoekIhz28U6zAWUm4Bg9XoCrianxyEltsbVewxZldFkQdtngrLpZUE_FDygpnRjWWpmSz299EmtreAVgyslPkDwTsRVQL2QiDsyicdxo4O-EjzsIwnUZJGj4EQeJHcRB4uMVZ4KfTeRyksyhOwyAJo_ji4feuqz-dpUkYzpI0iuPZLEofPAwFM1Kt-gfVvavLb4QkHDk?type=png)

### UC5: Extract & View Metadata/Images

![Flowchart UC5](https://mermaid.ink/img/pako:eNptUsFu3CAU_BVELqnkbGxT2zGqUlWbtqrU9JAmh3a9B4qfbRQMKeAmm93999qw6bpVfQAeb2aYwWwx1zVgihupH3nHjEO3V5VC4_fVjdXpyk8UvbMWHLqBnwNYt34VIMsO-P2S8Q62oS8U8uXbfaUC5AZYvZoGdA2O1cyx8089a8G--WHOLxujeyQ1ZxI1WtZg1oF1a0TbglkdZnS3JNQT3j85w7gTWqHPuhV8fTxHjfTRrQHWS-HQRyYlmI1nhaZQ7UH-g1DCdqerOztq_xLwaFEb4FOyWXx0dnY5S_lv6qm9-wZ252P-t_tF717S_BXNKx9Z_obC1mR1nslvB8cv3qzbSDg4bISU9ARIkzZ1xLXUhp7EcTwHBvIByS8g5-UMiSPcGlFj2jBpIcI9mJ5NNd5OIhV2HfRQYToua2buK1yp_Uh6YOq71j2mzgwjzeih7f6IDA_jr4YrwVrDjhCfZ6kH5TAlJPUamG7xE6ZpWi5IXqavkySPSZYkEd5gmsTl4iJLyoJkZZrkKcn2EX72p8aLoszTtMhLkmVFQUoSYaiF0-Y6vGj_sPe_AeAI638?type=png)

### UC6: Manage Vector Store Indices

![Flowchart UC6](https://mermaid.ink/img/pako:eNplU8FymzAU_BVGuaQz2AZUcNB0MtPalx7SQxJfinNQxQM0FpJHEpO4tv-9QqKJPeEi9N7u6u2CjoipGhBBjVCvrKPaRs_rrYzc82Td7rbyC4keqKQt9CAdgJrdy5cA-j7Yrlp1wHbRHnTPjeFKmpfQXKm-p7KuNgZ0ZEAAsyZioUi-_dGL-5UAqhebfU0tLJ5euWWd4wZ2qFZhcVpi5Dt1T_wpmfbTUCEO_48bxaq1O-cz_hEM2Gj94139Ebis4a161rxt3XibFSYTcuY7XLaT7i9leXO4rfzKGR1FSfQ0MAbGjEFc5BXNZvc-lI94fGmK4iqXsXEK9k6T2899b-oUvF0n43XDbBf-fXUyd-X0Ch46xh4ETHM3XAhyA7jJmjpmSihNbpIkuQQG8oRkd1Cw8gKJYtRqXiPSUGEgRr37Hei4R8dRZIts5z7YFhH3WlO926KtPDvSnsrfSvWIWD04mlZD272LDN7pmtNW0w8IOD96pQZpEcG48BqIHNEbIllWznFRZl_TtEhwnqYxOiCSJuX8Lk_LJc7LLC0ynJ9j9NefmsyXZZFly6LEeb5c4hLHCGpulX4IF8Pfj_M__v8E9Q?type=png)

## Class Diagram

![Class Diagram](https://i.imgur.com/dchEPzF.png)

## System Parameters

| Category              | Parameter         | Type    | Default Value    | Description                             |
| --------------------- | ----------------- | ------- | ---------------- | --------------------------------------- |
| **LLM Configuration** | `model_name`      | String  | gemini-1.5-flash | Primary LLM for reasoning and synthesis |
|                       | `temperature`     | Float   | 0.1              | Controls randomness of responses        |
| **RAG Ingestion**     | `chunk_size`      | Integer | 1024             | Number of characters per text chunk     |
|                       | `chunk_overlap`   | Integer | 200              | Overlap between consecutive chunks      |
|                       | `top_k`           | Integer | 5                | Number of source nodes to retrieve      |
| **Vector DB**         | `collection_name` | String  | research_docs    | Name of the ChromaDB collection         |
|                       | `embedding_model` | String  | nomic-embed-text | Model used for vector embeddings        |
| **MCP Configuration** | `mcp_server_url`  | String  | localhost:8000   | URL of the FastMCP server               |
|                       | `tools_enabled`   | List    | [search, fetch]  | List of active MCP tools                |

## Deployment Architecture

![Deployment Architecture](https://i.imgur.com/w74ch3a.png)

## References

[1] Jerry Liu et al., "LlamaIndex: A Framework for Constructing LLM Applications," 2024. [Online]. Available: <https://docs.llamaindex.ai/>

[2] Google DeepMind, "Gemini 1.5: Unlocking multimodal understanding across millions of tokens of context," Technical Report, 2024. [Online]. Available: <https://ai.google.dev/gemini-api/docs/models/gemini>

[3] Ollama Team, "Ollama: Get up and running with large language models," 2024. [Online]. Available: <https://ollama.com/>

[4] 3GPP, "Radio Resource Control (RRC); Protocol specification," 3rd Generation Partnership Project (3GPP), Technical Specification TS 38.331, 2024.

[5] O-RAN Alliance, "O-RAN Architecture Description," O-RAN Alliance, Technical Specification, 2024.

[6] Model Context Protocol (MCP) Specification, Anthropic & Community, 2024. [Online]. Available: <https://modelcontextprotocol.io/>

[7] Streamlit Team, "Streamlit: The fastest way to build and share data apps," 2024. [Online]. Available: <https://streamlit.io/>
