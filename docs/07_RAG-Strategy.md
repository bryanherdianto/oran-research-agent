# RAG Strategy

> [!NOTE]
> **STATUS**: `COMPLETED`  
> **DEADLINE**: `2026/01/23 17.00`

## References

- [The Chunking Paradigm: Recursive Semantic for RAG Optimization](https://aclanthology.org/2025.icnlsp-1.15.pdf)
- [Chunking Strategies for RAG: Fixed, Recursive, Semantic, Language-Based, and Context-Aware Approaches](https://matheusjerico.medium.com/chunking-strategies-for-rag-fixed-recursive-semantic-language-based-and-context-aware-4ab476aea7d1)
- [Metadata-Driven Retrieval-Augmented Generation for Financial Question Answering](https://arxiv.org/abs/2510.24402)
- [PARSE: LLM Driven Schema Optimization for Reliable Entity Extraction](https://arxiv.org/abs/2510.08623)
- [TableRAG: Million-Token Table Understanding with Language Models](https://arxiv.org/abs/2410.04739)
- [VILA: On Pre-training for Visual Language Models](https://arxiv.org/abs/2312.07533)
- [Automatic Retrieval-Augmented Generation of 6G Network Specifications for Use Cases](https://ieeexplore.ieee.org/document/10812961)

## Table of Contents

- [Chunking Strategies](#chunking-strategies)
  - [Semantic Chunking](#semantic-chunking)
  - [Recursive Chunking](#recursive-chunking)
  - [Comparison and Trade-offs](#comparison-and-trade-offs)
- [Metadata Schema Design](#metadata-schema-design)
  - [Core Fields](#core-fields)
  - [Source-Specific Fields](#source-specific-fields)
  - [Unified JSON Schema](#unified-json-schema)
- [Multi-Source Ingestion Strategy](#multi-source-ingestion-strategy)
  - [Technical Specifications](#technical-specifications)
    - [3GPP FTP Crawling](#3gpp-ftp-crawling)
    - [O-RAN Portal Scraping](#o-ran-portal-scraping)
  - [Academic Sources](#academic-sources)
    - [ArXiv API](#arxiv-api)
    - [IEEE Xplore Strategies](#ieee-xplore-strategies)
    - [ACM Digital Library](#acm-digital-library)
  - [Code Documentation](#code-documentation)
    - [OAI GitLab Scraping](#oai-gitlab-scraping)
- [PDF Parsing Challenges](#pdf-parsing-challenges)
  - [Double-Column Layouts](#double-column-layouts)
  - [Tables and Figures](#tables-and-figures)
- [Tests](#tests)
  - [Version 1](#version-1)
  - [Version 2](#version-2)
  - [Ingestion Pipeline](#ingestion-pipeline)

## Chunking Strategies

### Semantic Chunking

Semantic Chunking is a smart way to split a document into pieces. Instead of cutting every 500 words without thinking, it works more like a human reader. It only makes a cut when the topic changes.

Here is how it works. An AI model reads every sentence and compares it to the next one. If sentence A is about "Pricing" and sentence B is also about "Pricing," it keeps them together. But if sentence C suddenly talks about "Legal Disclaimers," the system notices a big difference in meaning. This difference is called a "semantic break." When this happens, the system makes a cut right there.

The benefit of this approach is that every chunk contains one complete idea. This helps the AI avoid getting confused by incomplete thoughts.

### Recursive Chunking

Recursive Chunking is a more practical approach. It focuses on the structure of the document rather than the meaning of the text.

Think of it like organizing books on a shelf by size. First, it tries to split the text using big dividers like double newlines (which usually mean new paragraphs). If a paragraph is still too long, it looks for smaller dividers like single newlines (sentences). If that is still not enough, it splits by spaces (words).

This method respects the visual layout of your document. Headers stay with their paragraphs. However, it does not actually understand what the text means. It just looks at formatting.

Recursive Chunking is the industry standard because it is fast, cheap, and works well for most documents. About 90% of use cases are handled well by this method.

### Comparison and Trade-offs

Choosing between these two methods comes down to quality versus cost.

Semantic Chunking is the premium option. It creates meaningful chunks that help the AI give better answers. But it is slow and expensive. You have to pay for an AI calculation for every sentence to find the best places to cut.

Recursive Chunking is the budget option. It is very fast and free to run because it only looks at punctuation and spacing. But sometimes it makes mistakes. It might cut a sentence in half or group two unrelated topics together just because they happened to be next to each other.

In practice, most engineers use Recursive Chunking for everyday data. They save Semantic Chunking for important or complex documents where accuracy really matters.

## Metadata Schema Design

### Core Fields

Core Fields are the universal "passport details" that every document must have, regardless of its source. These are the essential tags that allow your system to perform basic sorting and filtering.

In a PDF-based RAG system, the absolute essentials are the **Filename**, **Page Number**, **Publication Date**, and **Chunk ID**. Think of this like a library catalog card: even if the book is in a different language or genre, it always has a Title and an Author.

Without these core fields, your AI might find the perfect paragraph about "5G Architecture" but fail to tell the user whether it was written in 2015 (outdated) or 2026 (current). This makes the answer unreliable.

### Source-Specific Fields

While Core Fields are universal, Source-Specific Fields are the unique "fingerprints" that belong to specific types of documents.

For example, an ArXiv paper needs fields for **Primary Category** (e.g., `cs.NI`) and **Version** (v1 vs v2). A 3GPP document, on the other hand, needs completely different fields like **TDoc Number**, **Working Group** (e.g., RAN2), and **Meeting ID**.

If you try to force all documents into a single generic template, you lose the ability to ask powerful questions like "Show me only RAN2 contributions from the last meeting." By designing these specific fields, you allow your AI to act like a specialist who understands the unique language of each organization.

### Unified JSON Schema

The Unified JSON Schema acts as a "Universal Translator." It takes all of the messy, different fields from various sources and forces them into a single, clean structure that your code can understand.

Since you are collecting data from 3GPP (FTP servers), ArXiv (APIs), and O-RAN (websites), the raw data will look completely different in each case. The Unified Schema is a rigid JSON template that essentially says: "I do not care how the original data looked; in this system, every document must match this exact format."

```json
{
  "chunk_id": "UUID-ORAN-W1-001",
  "content": "Text string extracted from the document...",
  "core_metadata": {
    "title": "O-RAN Architecture Description",
    "source_type": "technical_specification",
    "provider": "O-RAN Alliance",
    "publication_date": "2023-10-12",
    "document_url": "https://spec-portal.org/...",
    "language": "en"
  },
  "location": {
    "file_name": "ORAN-WG1.O-AD.0-v08.00.pdf",
    "page_number": 14,
    "bbox": [10, 50, 500, 300]
  },
  "extended_metadata": {
    "spec_fields": {
      "doc_number": "ORAN-WG1.O-AD",
      "version": "08.00",
      "working_group": "WG1",
      "status": "Approved"
    },
    "academic_fields": {
      "doi": null,
      "journal": null,
      "authors": [],
      "categories": []
    }
  }
}
```

This approach has two key benefits. First, it ensures that a script written to process 3GPP documents will not crash when it encounters an ArXiv paper. Second, it maps the messy "Source-Specific" fields into a standardized `attributes` block, keeping your database clean and easy to query.

## Multi-Source Ingestion Strategy

### Technical Specifications

#### 3GPP FTP Crawling

Fetching data from the 3GPP FTP server in real-time is harder than it looks because it uses an old-fashioned file system instead of a modern API. The strategy uses a "List and Compare" method. Your script connects to the server regularly (like every hour) and scans specific folders to see if any files have been updated recently. If a file is newer than the one you already have, you download it. Since the server is huge and slow, you should focus on specific folders for active groups (like RAN WG2) to catch the latest technical documents as they are uploaded.

#### O-RAN Portal Scraping

The O-RAN Alliance portal is a bit more complicated because some parts require a login, though the main specifications are public. You cannot use a simple script to download them because the website uses dynamic parts that need a web browser to load. Instead, you use a "Headless Browser" (a browser that runs in the background without a window). This tool acts like a real person visiting the page, waits for the list of PDFs to appear, and checks if a newer version exists (like v5.00 instead of v4.00). If it finds something new, it downloads it. To achieve this, the system will likely utilize **Selenium** to handle the dynamic website content.

### Academic Sources

#### ArXiv API

Using ArXiv is the easiest part of the process because they offer a free, public API. To stay updated, you do not need to download the whole database. Instead, you can ask the API for the newest papers in specific categories, like Networking or Signal Processing. Your script runs this check every morning and fetches only the newest papers. By checking the unique ID of each paper, the system ensures it only processes new information without creating duplicates.

#### IEEE Xplore Strategies

IEEE Xplore is tricky because they charge for access. To avoid issues, we use a careful strategy. Your system monitors the titles and summaries of new papers through their public RSS feeds. Once it finds a relevant paper, it does not try to download it from IEEE. Instead, it searches for a free, legal version (like an author's manuscript) on other repositories. This is handled by **OpenAlex**, which helps find accessible versions of these research papers. This keeps your system updated with new research without breaking any rules or spending too much money.

#### ACM Digital Library

The ACM Digital Library is now much easier to use because they have moved to "Open Access" (free for everyone). The strategy here is to follow their "Sitemap," which is a simple list of all their files. Your script visits the pages for recent conferences and follows the links to the PDFs. Because the files are free, you can download them directly, making this a very reliable way to get new data. Similar to the IEEE strategy, the system uses **OpenAlex** to efficiently track and retrieve these open-access papers.

### Code Documentation

#### OAI GitLab Scraping

For OpenAirInterface (OAI), you are looking at code, not just PDFs. The best way to get real-time updates is to use the GitLab API. You can set it up so that the system is notified the moment a developer uploads new code. Your system then specifically looks for changes in documentation files (like Markdown files) or comments inside the code. This allows your RAG system to answer questions based on updates that were made only minutes ago.

## PDF Parsing Challenges

### Double-Column Layouts

Most scientific papers use a two-column layout. While humans naturally know to read down the left column before moving to the right, simple computer programs often read straight across the entire page line-by-line.

This creates **"Frankenstein sentences,"** where the first half of a sentence from the left column is accidentally glued to a completely unrelated sentence from the right. This results in garbled text that is impossible for an AI to understand.

**How to Fix It:**

- **Use Layout-Aware Parsers:** Tools like **Docling**, **Marker**, or **Unstructured.io** are smart enough to detect the white space between columns. They reorder the text into a single, logical flow, just like a human would read it.
- **Use AI Vision (VLMs):** Instead of just extracting text, you can send a screenshot of the page to advanced models like **GPT-4o** or **Claude 3.5 Sonnet**. These models can "see" the columns and transcribe them accurately.
- **Coordinate-Based Sorting:** If you are using basic tools like `PyMuPDF`, you can write code to sort text blocks by their physical position on the page (coordinates) to ensure the left column is processed before the right.

### Tables and Figures

Tables and charts are the "kryptonite" of standard text extraction. A table's meaning relies on its grid structure (rows and columns). When you strip away the grid lines, the data collapses into a confusing **"word soup."**

For example, the number "2025" might appear next to the word "Voltage," but without the grid, the AI can't tell if that means "2025 Volts" or "data from the year 2025." Figures are even harder because they are often images, meaning the data inside them is invisible to text-only AI.

**How to Fix It:**

- **Table-to-Markdown Conversion:** Use specialized tools like **PyMuPDF4LLM**, **Camelot**, **Tabula**, or **Table Transformers**. These tools recognize the grid and convert it into a Markdown table format (e.g., `| Column 1 | Column 2 |`), which AI models can read perfectly.
- **Use Multimodal AI:** Convert the page into an image and let a vision-capable AI describe the chart or figure in plain English. This turns visual data into searchable text.
- **Caption-Enriched Retrieval:** Always extract the **Figure Captions**. Even if the AI can't see the chart itself, the caption usually contains the main takeaways, providing enough context for the system to understand the data.

## Tests

### Version 1

The first version of the system already includes advanced features like identifying source pages (citations), refining search results (reranking), and finding information based on meaning (vector search).

**Current Limitations:**

- **Performance**: It takes a long time to read through large PDF documents. This is partly due to the high amount of data and limited processing power. A possible solution is changing the reranker and moving the initialization function outside the main loop to save time.
- **Accuracy**: Sometimes the AI gets confused and provides incorrect information (hallucination) or searches the wrong page in long documents. This can be fixed with better instructions (prompts). Additionally, the system should run **BM25 (Keyword Search)** alongside Vector Search. This prevents broad overview papers from overshadowing technical documents that contain specific keywords. Adding smart metadata tagging will also help the system find the right information.
- **Data Scope**: The system currently only searches through PDFs saved locally on your computer. It has not yet been connected to live online databases.
- **Tables and Images**: The system still struggles with visual data. The planned solution is to use a vision model alongside **PyMuPDF4LLM**. The vision model will first extract text and context from images, and then the Llama 3.1 RAG system will process the combined information.

![First Example v1](https://i.imgur.com/8L1WIwE.png)  
![Second Example v1](https://i.imgur.com/6IJLxjV.png)

### Version 2

Version 2 is the "advanced" upgrade of the RAG system. It solves the limitations of Version 1 by moving beyond simple text search and incorporating advanced retrieval and parsing techniques.

**Key Features:**

- **Hybrid Retrieval (Vector + BM25)**: Instead of just looking for "meaning," the system also looks for exact "keywords." This is crucial for telecom specs where specific technical terms (like `T310` or `RRC_CONNECTED`) might be missed by semantic search but are easily caught by keyword matching.
- **Multimodal Intelligence**: The system can now "see" diagrams. It uses a vision model (like Moondream) to transcribe charts and process images into text descriptions before they are indexed. However, this is still a weakness because Moondream doesn't describe the technical details within those images very well; using a model like Mistral-Small or other advanced open-source models might help.
- **Table Understanding**: Using **PyMuPDF4LLM**, tables are converted directly into Markdown format, preserving the grid structure that traditional parsers often destroy.
- **Unified Metadata Filtering**: Every chunk is tagged with its source organization, document ID, and version. This allows users to filter their search (e.g., "Only search 3GPP Rel-18 documents").

There was a problem because large tables were not parsed correctly in Version 2. To resolve this, **row-based chunking** was implemented and the chunk size was reduced to `CHUNK_SIZE = 800` with `CHUNK_OVERLAP = 50`. Only then did the system work correctly; a better long-term solution might be using an embedding model with a larger context window.

### Ingestion Pipeline

The Ingestion Pipeline is the automated system that keeps the RAG model's brain up to date. It is a series of scripts that automatically find, download, and organize technical data from various sources across the web.

**How it Works:**

1. **Automated Fetching**:
   - **3GPP**: Scans the FTP server for the latest technical specifications in specific series (like 38-series for 5G).
   - **O-RAN**: Uses **Selenium** to navigate the complex web portal and download the latest public specifications.
   - **OAI GitLab**: Scrapes documentation and technical notes directly from the OpenAirInterface code repositories.
   - **Academic Journals**: Uses **OpenAlex** to find legals and free versions of papers from major publishers like IEEE and ACM.
2. **Standardization**: All files (PDFs, ZIPs, and Markdown) are gathered into a single "processed" folder. ZIP files are automatically opened, and filenames are cleaned up to remove confusing characters.
3. **Metadata Injection**: While downloading, the system tags each file with its source and document type. This ensures that the system always knows where a piece of information came from and how old it is.
